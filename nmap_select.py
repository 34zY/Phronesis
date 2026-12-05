"""Phronesis NSE selector.

The default path reads an Nmap XML stream from stdin, chooses one NSE action per
open port, and prints the suggestion. It never runs a script unless --run is set.
"""
import argparse
import io
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from nseft.library import (
    DEFAULT_CATEGORIES, EXTERNAL_CATEGORY, RISKY_CATEGORIES, default_safe,
    hash_file, legacy_scripts_dir, load_catalog as load_library_catalog,
    resolve_library, script_metadata,
)
from nseft.output import (Logger, result_json, result_line, shell_command, suggest_line, table,
                          write_file)
from nseft.personal import index_personal, merge_catalogs, personal_rows
from nseft.profiles import load_profile
from nseft.scoring import (TRAINED_MAX_CANDIDATES, TRAINED_MAX_PROMPT_TOKENS, in_training_range,
                           load_calibration, rank_candidates, softmax)
from nseft.services import infer_families
from nseft.templates import apply_templates, load_templates
from nseft.weights import WeightsError, resolve_model_dir

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
CAT = ROOT / "data/nse-catalog.jsonl"
WINDOWS = os.name == "nt"
SCRIPTS_DIR = legacy_scripts_dir()
PERSONAL_DIR = Path(os.environ.get("NSE_PERSONAL", "D:/nse-scripts" if WINDOWS else "~/nse-scripts")).expanduser()
MODEL_DIR = resolve_model_dir(download=False, repo_root=ROOT)
FAMILY = {
    "http": ("http-", "ssl-", "vhost-", "banner"), "https": ("http-", "ssl-", "banner"),
    "ssh": ("ssh", "ssh2-", "banner"), "ftp": ("ftp-", "banner"),
    "smtp": ("smtp-", "pop3-", "banner"), "pop3": ("pop3-", "banner"),
    "redis": ("redis-", "banner"), "mysql": ("mysql-", "banner"),
    "postgresql": ("pgsql-", "banner"), "memcached": ("memcached-", "banner"),
    "imap": ("imap-", "banner"), "snmp": ("snmp-", "banner"),
    "domain": ("dns-", "banner"), "dns": ("dns-", "banner"),
    "mongodb": ("mongodb-", "banner"),
    "microsoft-ds": ("smb-", "banner"), "smb": ("smb-", "banner"),
    "netbios-ssn": ("smb-", "banner"), "tls": ("ssl-", "banner"),
}
PORT_FAMILY = {80: "http", 443: "https", 8000: "http", 8080: "http", 8443: "https", 5000: "http", 9000: "http"}
DEFAULTS = {"banner", "default", "http-title", "http-server-header", "http-robots.txt", "http-methods",
            "http-git", "http-favicon", "ssl-cert", "ssl-enum-ciphers", "ssh-hostkey", "ssh2-enum-algos",
            "ftp-anon", "smtp-commands", "redis-info"}


def c(code, s):
    if os.environ.get("NO_COLOR") or not (os.environ.get("FORCE_COLOR") or sys.stdout.isatty()):
        return s
    return f"\033[{code}m{s}\033[0m"


def norm(s):
    return re.sub(r"[|_\\`'\"]+", " ", re.sub(r"\s+", " ", (s or "").lower())).strip()


def valid_target(value):
    """Reject Nmap option injection while allowing hostnames, IPs, and CIDRs."""
    if not value or value.startswith("-") or not re.fullmatch(r"[A-Za-z0-9_.:/%-]+", value):
        return False
    try:
        ipaddress.ip_network(value, strict=False)
        return True
    except ValueError:
        return bool(re.fullmatch(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\.?", value))


def valid_script_id(value):
    return not value.startswith("-") and bool(re.fullmatch(r"[A-Za-z0-9_.-]+", value)) and value not in (".", "..")


def build_catalog(scripts_dir=None, library=None):
    """Build catalog rows in memory; write data/nse-catalog.jsonl only for a legacy dir."""
    scripts_dir = Path(scripts_dir or SCRIPTS_DIR)
    rows = [script_metadata(path, "nmap-official", library or scripts_dir)
            for path in sorted(scripts_dir.rglob("*.nse"))]
    if not rows:
        raise SystemExit(f"aucun .nse sous {scripts_dir} : definir NSE_SCRIPTS")
    if library is None:
        CAT.parent.mkdir(parents=True, exist_ok=True)
        CAT.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                               for row in rows), encoding="utf-8")
    return rows


def load_catalog(datadir=None):
    library = resolve_library(datadir)
    if library:
        return load_library_catalog(library / "catalog.jsonl", library), library
    if CAT.is_file():
        return load_library_catalog(CAT), None
    if SCRIPTS_DIR.is_dir():
        return build_catalog(), None
    raise SystemExit("bibliothèque NSE introuvable: utiliser --datadir ou definir NSE_SCRIPTS")


def host_states(source):
    """-> [{host, ports:[{port, service_name, known, uncertain, done}]} dans le format vu au train."""
    raw = source.read() if hasattr(source, "read") else Path(source).read_bytes()
    if len(raw) > 20 * 1024 * 1024 or b"<!ENTITY" in raw.upper():
        raise ValueError("XML trop volumineux ou contenant des entités")
    root = ET.fromstring(raw)
    out = []
    for host in root.findall("host"):
        addr = next((a.get("addr") for a in host.findall("address") if a.get("addrtype") == "ipv4"),
                    host.get("name") or "?")
        ports = []
        for pt in host.findall("ports/port"):
            st = pt.find("state")
            if st is None or st.get("state") != "open":
                continue
            port = int(pt.get("portid"))
            known, uncertain = [f"port {port}/tcp open"], []
            svc = pt.find("service")
            name = (svc.get("name") if svc is not None else "") or ""
            prod = svc.get("product") if svc is not None else None
            conf = int((svc.get("conf") if svc is not None else 0) or 0)
            if prod and conf >= 7:
                known.append(f"service {port}: {prod} {svc.get('version', '')}".strip())
            elif prod:
                known.append(f"service {port}: {prod}")
            elif name:
                uncertain.append(f"service {port}: {name}")
            done, outputs = set(), []
            for script in pt.findall("script"):
                done.add(script.get("id"))
                output = script.find("output")
                text = (output.text if output is not None and output.text else None) or script.get("output") or ""
                outputs.extend(norm(x) for x in re.split(r"[\r\n]+", text) if len(norm(x)) >= 10)
            known.extend(item for item in outputs if not any(item in known_item or known_item in item
                                                              for known_item in known))
            ports.append({"port": port, "protocol": pt.get("protocol") or "tcp",
                          "service": name, "product": prod or "",
                          "version": (svc.get("version", "") if svc is not None else "") or "",
                          "tunnel": (svc.get("tunnel", "") if svc is not None else "") or "",
                          "servicefp": (svc.get("servicefp", "") if svc is not None else "") or "",
                          "known": known[:12], "uncertain": uncertain[:6],
                          "evidence": known + uncertain, "done": done})
        out.append({"host": addr, "ports": ports,
                    "host_scripts": [{"id": s.get("id"), "output": s.get("output") or ""}
                                     for s in host.findall("hostscript/script")]})
        if len(out) > 1024:
            raise ValueError("XML dépasse la limite de 1024 hôtes")
    return out


def _row_path(row, library):
    path = Path(row.get("path", ""))
    if not path.is_absolute():
        if library:
            path = Path(library) / path
        elif len(path.parts) > 1 and path.parts[0] == "scripts":
            path = SCRIPTS_DIR / path.name
        else:
            path = SCRIPTS_DIR / path
    return path


def _manual_row(script_id, catalog, library):
    for row in catalog:
        if row["script_id"] == script_id:
            return row
    for path in PERSONAL_DIR.rglob(f"{script_id}.nse"):
        text = path.read_text(encoding="utf-8", errors="replace")
        row = script_metadata(path, "personal", None, "unlicensed")
        row["description"] = row["description"] or script_id
        row["path"] = str(path)
        return row
    return None


def _auto_allowed(row, allow_risky, all_scripts=False, personal_auto=False, allow_external=False):
    source = row.get("source", "nmap-official")
    categories = set(row.get("categories", []))
    if source == "personal":
        return personal_auto and bool(row.get("auto_allowed")) and (
            allow_external or EXTERNAL_CATEGORY not in categories)
    if source != "nmap-official" and not all_scripts:
        return False
    if EXTERNAL_CATEGORY in categories:
        return allow_external
    if categories & RISKY_CATEGORIES:
        return allow_risky
    if source == "nmap-official":
        if "auto_allowed" in row:
            return bool(row["auto_allowed"])
        return bool(categories & DEFAULT_CATEGORIES) or not categories
    return bool(categories & DEFAULT_CATEGORIES)


def pick_candidates(svc, port, done, catalog, manual, cap, allow_risky=False,
                    all_scripts=False, families=None, personal_auto=False,
                    allow_external=False):
    if manual:
        ids = list(dict.fromkeys(s.strip() for s in manual.split(",") if s.strip()))
        invalid = sorted(sid for sid in ids if not valid_script_id(sid))
        if invalid:
            raise ValueError(f"identifiant NSE invalide: {invalid[0]!r}")
        found = []
        for sid in ids:
            row = _manual_row(sid, catalog, None)
            if row:
                found.append(row)
        return found[:cap]
    if families:
        prefixes = []
        wanted = []
        for item in families:
            name = item["name"] if isinstance(item, dict) else item
            wanted.append(name)
            prefixes.extend(FAMILY.get(name, (name,)))
        prefs = tuple(dict.fromkeys(prefix for prefix in prefixes if prefix))
        wanted = set(wanted)
    else:
        wanted = set()
        prefs = FAMILY.get(svc)
        if not prefs and port in PORT_FAMILY:
            prefs = FAMILY[PORT_FAMILY[port]]
        prefs = prefs or tuple(p for p in (svc.split("-")[0], "banner") if p)
    def matches(row):
        if any(row["script_id"].startswith(prefix) or prefix == row["script_id"]
               for prefix in prefs if prefix):
            return True
        return (row.get("source") == "personal" and personal_auto
                and bool(set(row.get("families", [])) & wanted))
    pool = [row for row in catalog if row["script_id"] not in done
            and matches(row)
            and _auto_allowed(row, allow_risky, all_scripts, personal_auto, allow_external)]
    ordered = sorted(pool, key=lambda row: (
        row["script_id"] not in DEFAULTS,
        0 if row.get("source") == "personal" else 1 if row.get("source", "nmap-official") == "nmap-official" else 2,
        row["script_id"]))
    return ordered[:cap]


def resolve_nmap():
    native = shutil.which("nmap")
    if native:
        return [native], False
    if WINDOWS and shutil.which("wsl"):
        return ["wsl", "nmap"], True
    raise RuntimeError("nmap introuvable : installez Nmap, ou WSL avec Nmap sous Windows")


def nmap_path(path, use_wsl=None):
    if use_wsl is None:
        use_wsl = WINDOWS
    path = Path(path).resolve()
    if not use_wsl:
        return str(path)
    value = path.as_posix()
    return "/mnt/" + value[0].lower() + value[2:]


def nmap_command(base, library, use_wsl):
    if library and use_wsl:
        return ["wsl", "env", f"NMAPDIR={nmap_path(library, True)}", "nmap"] + base
    if library:
        return ["nmap"] + base
    return (["wsl", "nmap"] if use_wsl else ["nmap"]) + base


def nmap_env(library, use_wsl):
    if not library or use_wsl:
        return None
    env = os.environ.copy()
    env["NMAPDIR"] = str(Path(library).resolve())
    return env


def run_nmap(argv, timeout, env=None, capture=False, stderr=None):
    return subprocess.run(argv, timeout=timeout, env=env, stdin=subprocess.DEVNULL,
                          cwd=tempfile.gettempdir(), text=capture,
                          stdout=subprocess.PIPE if capture else stderr,
                          stderr=subprocess.PIPE if capture else stderr)


def xml_from_stdin():
    data = sys.stdin.buffer.read()
    if not data.strip():
        raise ValueError("stdin vide : fournir un XML Nmap (-oX -)")
    return io.BytesIO(data)


def script_argument(row, library, use_wsl):
    path = _row_path(row, library)
    if row.get("source", "nmap-official") == "nmap-official":
        return row["script_id"]
    return nmap_path(path, use_wsl)


def verify_script(row, library, personal_root=None):
    path = _row_path(row, library)
    if not path.is_file():
        raise ValueError(f"script introuvable: {path}")
    if hash_file(path) != row.get("script_sha256"):
        raise ValueError(f"empreinte du script modifiée: {path}")
    if row.get("source") == "personal":
        root = Path(personal_root).expanduser().resolve() if personal_root else PERSONAL_DIR.resolve()
    else:
        root = Path(library).resolve() if library else PERSONAL_DIR.resolve()
    if root not in path.resolve().parents and path.resolve() != root:
        raise ValueError(f"script hors bibliothèque: {path}")
    return path


def make_parser():
    parser = argparse.ArgumentParser(
        prog="phronesis",
        description="Choisit un script NSE utile, ou STOP, à partir d'un XML Nmap.",
        epilog="Sous-commandes: suggest, index, update-db.")
    parser.add_argument("target", nargs="?", help="hôte/IP à scanner si aucun XML n'est fourni")
    parser.add_argument("-p", "--ports", default="")
    parser.add_argument("--xml", help="XML Nmap existant, ou - pour stdin")
    parser.add_argument("--scripts", default="", help="candidats forcés, ex: http-title,ssl-cert")
    parser.add_argument("--top", type=int, default=None,
                        help="nombre maximal de candidats par port (défaut: 8)")
    parser.add_argument("--datadir", help="racine de la bibliothèque NSE (scripts/ et nselib/)")
    parser.add_argument("--personal-dir", help="dossier des scripts NSE personnels")
    parser.add_argument("--personal-overrides", action="store_true",
                        help="un script perso remplace un script officiel de même identifiant")
    parser.add_argument("--allow-undocumented-personal", action="store_true")
    parser.add_argument("--model-dir", help="dossier local du modèle Phronesis Safetensors")
    parser.add_argument("--device", default=None)
    parser.add_argument("--allow-risky", action="store_true",
                        help="autorise les scripts officiels intrusive/brute/dos/exploit")
    parser.add_argument("--all-scripts", action="store_true",
                        help="inclut les scripts communautaires sûrs dans le pool automatique")
    parser.add_argument("--allow-external", action="store_true",
                        help="autorise les scripts qui contactent un service tiers")
    parser.add_argument("--all-candidates", action="store_true",
                        help="note tout le pool filtré au lieu de le plafonner")
    parser.add_argument("--templates", action="append", default=[],
                        help="fichier ou dossier de templates YAML/JSON (répétable)")
    parser.add_argument("--no-templates", action="store_true")
    parser.add_argument("--max-candidates", type=int, default=None,
                        help="candidats notés par port en mode suggest (défaut: 24)")
    parser.add_argument("--top-k", type=int, default=None,
                        help="suggestions affichées par port (défaut: 8)")
    parser.add_argument("--min-prob", type=float, default=None)
    parser.add_argument("--stop-threshold", type=float, default=None)
    parser.add_argument("--method", choices=("sequence", "generative"), default=None)
    parser.add_argument("--profile", help="profil YAML/JSON de suggestions")
    parser.add_argument("--explain", action="store_true")
    parser.add_argument("--timeout", type=float, default=300.0, help="timeout Nmap en secondes")
    parser.add_argument("--format", choices=("lines", "table", "jsonl", "commands"), default=None)
    parser.add_argument("-json", "--json", action="store_true", help="sortie JSONL")
    parser.add_argument("--table", action="store_true", help="sortie tableau")
    parser.add_argument("--commands", action="store_true", help="sortie commandes seulement")
    parser.add_argument("-silent", "--silent", action="store_true")
    parser.add_argument("-nc", "--no-color", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("-o", "--output", help="écrit les résultats dans un fichier")
    parser.add_argument("-version", "--version", action="store_true")
    parser.add_argument("--catalog", action="store_true", help="affiche le catalogue et quitte")
    parser.add_argument("--run", action="store_true", help="exécute les scripts proposés")
    return parser


def command_for(host, ps, selected, library):
    native, use_wsl = resolve_nmap()
    script_arg = script_argument(selected, library, use_wsl)
    base = ["-Pn", "-sV"]
    if ps.get("protocol") == "udp":
        base.append("-sU")
    base += ["-p", str(ps["port"]), "--script", script_arg, host]
    return nmap_command(base, library, use_wsl)


def index_main(argv):
    parser = argparse.ArgumentParser(prog="phronesis index")
    parser.add_argument("--personal", required=True, help="dossier des scripts NSE personnels")
    parser.add_argument("--output", required=True, help="catalogue JSONL à écrire")
    parser.add_argument("--include-undocumented", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = index_personal(args.personal, args.output, args.include_undocumented)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "doctor":
        from nseft.doctor import main as doctor_main
        return doctor_main(argv[1:])
    suggest_mode = bool(argv and argv[0] == "suggest")
    if suggest_mode:
        argv = argv[1:]
    if argv and argv[0] == "update-db":
        from nseft.update_db import main as update_main
        return update_main(argv[1:])
    if argv and argv[0] == "index":
        return index_main(argv[1:])
    parser = make_parser()
    args = parser.parse_args(argv)
    args.suggest_mode = suggest_mode
    profile = {}
    if args.profile:
        try:
            profile = load_profile(args.profile)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            parser.error(f"profil illisible: {exc}")
        base = Path(args.profile).resolve().parent
        profile["templates"] = [str(path if Path(path).is_absolute() else base / path)
                                for path in profile.get("templates", [])]
    for key, default in (("top", 8), ("max_candidates", 24), ("top_k", 8),
                         ("min_prob", 0.0), ("stop_threshold", 0.5), ("format", "lines")):
        if getattr(args, key) is None:
            setattr(args, key, profile.get(key, default))
    for key in ("all_scripts", "allow_risky", "allow_external"):
        setattr(args, key, getattr(args, key) or profile.get(key, False))
    for key in ("datadir", "personal_dir", "model_dir", "device", "method"):
        if getattr(args, key) is None and key in profile:
            setattr(args, key, profile[key])
    if profile.get("templates"):
        args.templates = profile["templates"] + args.templates
    if args.version:
        try:
            from importlib.metadata import version
            print(f"phronesis {version('phronesis-nse')}")
        except Exception:
            print("phronesis 0.3.1")
        return 0
    if args.top < 1:
        parser.error("--top doit être supérieur ou égal à 1")
    if args.target and not valid_target(args.target):
        parser.error("cible invalide ; utiliser un nom d'hôte, une adresse IP ou un CIDR")
    logger = Logger(args.silent, args.no_color, args.verbose)
    if args.json:
        args.format = "jsonl"
    if args.table:
        args.format = "table"
    if args.commands:
        args.format = "commands"
    if not args.catalog and not args.target and not args.xml and sys.stdin.isatty():
        parser.print_help()
        return 0

    try:
        catalog, library = load_catalog(args.datadir)
    except (ValueError, SystemExit) as exc:
        logger.error(str(exc))
        return 1
    personal_auto = False
    if args.personal_dir:
        try:
            personal = personal_rows(args.personal_dir, args.allow_undocumented_personal)
            catalog, diagnostics = merge_catalogs(catalog, personal, args.personal_overrides)
            personal_auto = True
            logger.info(f"scripts personnels: {len(personal)} indexés, "
                        f"{len(diagnostics)} doublon(s) ignoré(s)")
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            logger.error(f"scripts personnels illisibles: {exc}")
            return 1
    templates = []
    if args.templates and not args.no_templates:
        try:
            templates = load_templates(args.templates)
            logger.info(f"templates chargés: {len(templates)}")
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            logger.error(f"templates illisibles: {exc}")
            return 1
    if args.catalog:
        for row in catalog:
            print(result_json(row) if args.format == "jsonl" else row["script_id"])
        return 0

    try:
        if args.xml == "-":
            source = xml_from_stdin()
        elif args.xml:
            source = Path(args.xml)
        elif args.target:
            native, use_wsl = resolve_nmap()
            base = ["-Pn", "-sV", "-n"]
            if args.ports:
                base += ["-p", args.ports]
            base += ["-oX", "-", args.target]
            command = nmap_command(base, library, use_wsl)
            logger.info("scan baseline: " + shell_command(command))
            result = run_nmap(command, args.timeout, nmap_env(library, use_wsl), capture=True)
            if result.returncode:
                logger.error(result.stderr.strip() or "nmap a échoué")
                return 1
            source = io.BytesIO(result.stdout.encode())
        elif not sys.stdin.isatty():
            source = xml_from_stdin()
        else:
            parser.print_help()
            return 0
        states = host_states(source)
    except (ValueError, OSError, ET.ParseError, subprocess.TimeoutExpired, RuntimeError) as exc:
        logger.error(str(exc))
        return 2

    safe_count = sum(1 for row in catalog
                     if _auto_allowed(row, False, args.all_scripts, personal_auto, args.allow_external))
    pool_name = "all" if args.all_scripts else "safe"
    logger.info(f"bibliothèque: {len(catalog)} scripts, pool {pool_name}: {safe_count}")

    pending = []
    for host in states:
        for ps in host["ports"]:
            families = infer_families(ps)
            cands = pick_candidates(ps["service"], ps["port"], ps["done"], catalog,
                                    args.scripts,
                                    10000 if args.all_candidates else
                                    (args.max_candidates if args.suggest_mode else args.top),
                                    args.allow_risky,
                                    args.all_scripts, families=families,
                                    personal_auto=personal_auto,
                                    allow_external=args.allow_external)
            boosts, reasons, forced_stop, matched_templates = {}, {}, False, []
            if templates:
                template_state = {"port": ps["port"], "service": ps["service"] or "unknown"}
                template_evidence = {
                    "port": ps["port"], "protocol": ps.get("protocol", "tcp"),
                    "service": ps["service"] or "", "product": ps.get("product", ""),
                    "version": ps.get("version", ""), "tunnel": ps.get("tunnel", ""),
                    "evidence": ps.get("evidence", []),
                }
                cands, boosts, reasons, forced_stop, matched_templates = apply_templates(
                    templates, template_state, template_evidence, ps["done"], cands, catalog,
                    lambda row: _auto_allowed(row, args.allow_risky, args.all_scripts,
                                              personal_auto, args.allow_external))
            pending.append({"host": host["host"], "ps": ps, "candidates": cands,
                            "families": families, "boosts": boosts, "reasons": reasons,
                            "forced_stop": forced_stop, "templates": matched_templates})
    if not pending:
        logger.warn("aucun port ouvert dans le XML")
        return 0
    if not any(item["candidates"] for item in pending):
        logger.warn("aucun candidat pour les ports analysés")
        return 0

    try:
        import torch
        from nseft.phronesis import UnlistedAction, choose_action, load_model
    except ImportError as exc:
        logger.error(f"environnement d'inférence incomplet ({exc})")
        return 1
    device = args.device or ("cuda:0" if torch.cuda.is_available() else "cpu")
    model_dir = Path(args.model_dir).resolve() if args.model_dir else MODEL_DIR
    if model_dir is None and not args.model_dir:
        try:
            model_dir = resolve_model_dir(download=True, repo_root=ROOT)
        except WeightsError as exc:
            logger.error(f"modèle Phronesis : {exc}")
            return 1
    if model_dir is None or not (model_dir / "model.safetensors").is_file():
        logger.error("modèle Phronesis introuvable ; utiliser --model-dir")
        return 1
    logger.info(f"chargement du modèle depuis {model_dir} sur {device}")
    try:
        model, tokenizer = load_model(model_dir, device)
    except Exception as exc:
        logger.error(f"chargement du modèle impossible: {exc}")
        return 1

    records = []
    commands = []
    failures = 0
    started = time.perf_counter()
    try:
        calibration = load_calibration()
    except ValueError as exc:
        logger.error(f"calibration invalide: {exc}")
        return 1
    method = "sequence" if args.suggest_mode else (args.method or "generative")

    def candidate_record(row, source_row, pre_probabilities, boosts, reasons):
        return {
            "script_id": row["script_id"],
            "rank": row.get("rank"),
            "score": round(row["score"], 6),
            "probability": round(row["probability"], 6),
            "probability_pre_template": round(pre_probabilities.get(row["script_id"], row["probability"]), 6),
            "probability_kind": "sequence_softmax",
            "temperature": calibration["temperature"],
            "calibrated": calibration["calibrated"],
            "calibration_scope": calibration["calibration_scope"],
            "confidence": "uncalibrated",
            "support": "trained_id" if source_row.get("source", "nmap-official") == "nmap-official" else "zero_shot",
            "source": source_row.get("source", "nmap-official"),
            "documented": bool(source_row.get("documented", True)),
            "auto_allowed": bool(source_row.get("auto_allowed", True)),
            "runnable": True,
            "template_boosts": [{"template": template,
                                 "delta": round(boosts.get(row["script_id"], 0.0), 6)}
                                for template in reasons.get(row["script_id"], [])],
        }

    for item in pending:
        host = item["host"]
        ps = item["ps"]
        cands = item["candidates"]
        families = item["families"]
        boosts = item["boosts"]
        reasons = item["reasons"]
        if not cands or item["forced_stop"]:
            decision = "STOP" if item["forced_stop"] else "SKIP"
            record = {"host": host, "port": ps["port"], "protocol": ps.get("protocol", "tcp"),
                      "service": ps["service"], "decision": decision, "script": None,
                      "summary": "aucun candidat" if decision == "SKIP" else "template stop",
                      "command": None, "seconds": 0.0, "families": families,
                      "templates": item["templates"]}
            records.append(record)
            if args.format == "jsonl":
                print(result_json(record))
            elif args.format == "table":
                pass
            else:
                print(result_line(host, ps["port"], ps["service"], decision, args.no_color,
                                  ps.get("protocol", "tcp")))
            continue
        state = {"host": host, "port": ps["port"], "service": ps["service"] or "unknown",
                 "known_findings": ps["known"], "uncertain_findings": ps["uncertain"]}
        began = time.perf_counter()
        if method == "sequence":
            try:
                ranked = rank_candidates(model, tokenizer, state, cands, calibration["temperature"])
            except Exception as exc:
                logger.error(f"port {ps['port']}/{ps.get('protocol', 'tcp')} : notation impossible ({exc})")
                return 1
            pre_probabilities = {row["script_id"]: row["probability"] for row in ranked}
            for row in ranked:
                row["score"] += boosts.get(row["script_id"], 0.0)
            post = softmax([row["score"] for row in ranked], calibration["temperature"])
            for row, probability in zip(ranked, post):
                row["probability"] = probability
            stop_row = next(row for row in ranked if row["script_id"] == "STOP")
            choices = [row for row in ranked if row["script_id"] != "STOP"]
            choices.sort(key=lambda row: (-row["probability"], row["script_id"]))
            for index, row in enumerate(choices, 1):
                row["rank"] = index
            top = [row for row in choices[:max(0, args.top_k)]
                   if row["probability"] >= args.min_prob]
            action = "STOP"
            if top and top[0]["probability"] >= args.min_prob and stop_row["probability"] < args.stop_threshold:
                action = top[0]["script_id"]
            selected = next((row for row in cands if row["script_id"] == action), None)
            command = command_for(host, ps, selected, library) if selected else None
            if command:
                commands.append(command)
            seconds = round(time.perf_counter() - began, 3)
            source_by_id = {row["script_id"]: row for row in cands}
            record = {
                "schema": "phronesis-rank-v1" if args.suggest_mode else "phronesis-select-v1",
                "host": host, "port": ps["port"], "protocol": ps.get("protocol", "tcp"),
                "service": ps["service"], "method": "sequence",
                "families": families, "decision": action,
                "script": action if selected else None,
                "summary": selected["description"] if selected else "",
                "command": shell_command(command) if command else None,
                "seconds": seconds,
                "templates": item["templates"],
                "in_training_range": in_training_range(len(cands), ranked[0]["prompt_tokens"]),
                "candidates": [candidate_record(row, source_by_id[row["script_id"]],
                                                pre_probabilities, boosts, reasons)
                                for row in top],
                "stop": {"score": round(stop_row["score"], 6),
                         "probability": round(stop_row["probability"], 6), "boost": 0.0},
            }
            # Template attribution is carried separately to keep the schema simple.
            for row in record["candidates"]:
                row["template_hits"] = reasons.get(row["script_id"], [])
            records.append(record)
            if args.format == "jsonl":
                print(result_json(record))
            elif args.format == "commands":
                if command:
                    print(shell_command(command))
            elif args.format == "table":
                pass
            else:
                if args.suggest_mode:
                    for row in top:
                        suffix = ""
                        if args.explain and reasons.get(row["script_id"]):
                            suffix = " templates=" + ",".join(reasons[row["script_id"]])
                        print(suggest_line(host, ps["port"], ps["service"], row["rank"],
                                           row["script_id"], row["probability"], args.no_color,
                                           ps.get("protocol", "tcp")) + suffix)
                elif action != "STOP":
                    print(result_line(host, ps["port"], ps["service"], action, args.no_color,
                                      ps.get("protocol", "tcp")))
                if action == "STOP":
                    print(result_line(host, ps["port"], ps["service"], "STOP", args.no_color,
                                      ps.get("protocol", "tcp")))
                if command:
                    logger.info("commande: " + shell_command(command))
        else:
            try:
                action = choose_action(model, tokenizer, state, cands)
            except UnlistedAction as exc:
                logger.warn(f"port {ps['port']}/{ps.get('protocol', 'tcp')} : {exc}, traité comme STOP")
                action = "STOP"
            except ValueError as exc:
                logger.error(f"port {ps['port']}/{ps.get('protocol', 'tcp')} : sortie Phronesis invalide ({exc})")
                records.append({"host": host, "port": ps["port"],
                                "protocol": ps.get("protocol", "tcp"),
                                "service": ps["service"], "decision": "INVALID", "script": None,
                                "summary": str(exc), "command": None,
                                "seconds": round(time.perf_counter() - began, 3),
                                "families": families})
                failures += 1
                continue
            except Exception as exc:
                logger.error(f"port {ps['port']}/{ps.get('protocol', 'tcp')} : inférence impossible ({exc})")
                return 1
            if action == "STOP":
                # La génération sur-prédit STOP : on garde un script qui bat STOP malgré STOP_MARGIN.
                action = rank_candidates(model, tokenizer, state, cands,
                                         calibration["temperature"])[0]["script_id"]
            selected = next((row for row in cands if row["script_id"] == action), None)
            command = command_for(host, ps, selected, library) if selected else None
            if command:
                commands.append(command)
            seconds = round(time.perf_counter() - began, 3)
            record = {"host": host, "port": ps["port"], "protocol": ps.get("protocol", "tcp"),
                      "service": ps["service"], "decision": action,
                      "script": action if selected else None,
                      "summary": selected["description"] if selected else "",
                      "command": shell_command(command) if command else None, "seconds": seconds,
                      "families": families, "templates": item["templates"]}
            records.append(record)
            if args.format == "jsonl":
                print(result_json(record))
            elif args.format == "commands":
                if command:
                    print(shell_command(command))
            elif args.format == "table":
                pass
            else:
                print(result_line(host, ps["port"], ps["service"], action, args.no_color,
                                  ps.get("protocol", "tcp")))
                if command:
                    logger.info("commande: " + shell_command(command))
        if args.run and selected:
            try:
                verify_script(selected, library, args.personal_dir)
            except ValueError as exc:
                logger.error(f"exécution refusée: {exc}")
                failures += 1
                continue
            logger.info("exécution: " + shell_command(command))
            native, use_wsl = resolve_nmap()
            result = run_nmap(command, args.timeout, nmap_env(library, use_wsl), stderr=sys.stderr)
            if result.returncode:
                logger.error(f"nmap a échoué sur le port {ps['port']}")
                failures += 1

    if args.format == "table":
        table(records, args.no_color)
        if commands:
            print()
            for command in commands:
                print(shell_command(command))
    outside = sum(1 for record in records if record.get("in_training_range") is False)
    if outside:
        logger.warn(f"{outside} port(s) hors de la plage d'entraînement "
                    f"(> {TRAINED_MAX_CANDIDATES} candidats ou > {TRAINED_MAX_PROMPT_TOKENS} jetons) : "
                    "classement peu fiable, à vérifier à la main")
    elapsed = round(time.perf_counter() - started, 3)
    selected_count = sum(1 for record in records if record["decision"] not in ("STOP", "SKIP", "INVALID"))
    stop_count = sum(1 for record in records if record["decision"] == "STOP")
    logger.info(f"stats: {len(states)} hôte(s), {len(pending)} port(s), "
                f"{selected_count} sélection(s), {stop_count} STOP, {failures} erreur(s), {elapsed}s")
    lines = [result_json(record) if args.format == "jsonl"
             else result_line(record["host"], record["port"], record["service"],
                              record["decision"], args.no_color, record.get("protocol", "tcp"))
             for record in records]
    if args.format == "commands":
        lines = [shell_command(command) for command in commands]
    if args.output:
        try:
            write_file(args.output, lines)
        except OSError as exc:
            logger.error(f"écriture impossible: {exc}")
            return 1
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0)
    except KeyboardInterrupt:
        raise SystemExit(130)
"""Build the bundled NSE library from the local script collections.

Usage:
  python tools/build_nse_library.py --source D:\\nse-scripts --dest nse-library --update
  python tools/build_nse_library.py --check
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.library import (  # noqa: E402
    default_safe, hash_file, parse_categories, parse_license, script_metadata,
    verify_library,
)

OFFICIAL_COMMIT = "f06480daed9a9b2cdce61904222cc87788afdf84"
OFFICIAL_URL = "https://github.com/nmap/nmap"
OFFICIAL_VERSION = "7.992"
COMMUNITY = (
    ("cldrn", "nmap-nse-scripts-cldrn", "https://github.com/cldrn/nmap-nse-scripts", "unlicensed"),
    ("hackertarget", "nmap-nse-scripts-hackertarget", "https://github.com/hackertarget/nmap-nse-scripts", "see LICENSE"),
    ("vulners", "nmap-vulners", "https://github.com/vulnersCom/nmap-vulners", "see LICENSE"),
    ("psc4re", "NSE-scripts", "https://github.com/psc4re/NSE-scripts", "unlicensed"),
    ("personal", "perso-demo", "local personal scripts", "unlicensed"),
)
VALID_ID = re.compile(r"[A-Za-z0-9_.-]+")


def run(command, cwd=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"command failed: {' '.join(command)}\n{result.stderr.strip()}")
    return result.stdout.strip()


def safe_extract(tar_path, destination):
    destination = Path(destination)
    with tarfile.open(tar_path) as archive:
        for member in archive.getmembers():
            name = PurePosixPath(member.name)
            if name.is_absolute() or ".." in name.parts or member.issym() or member.islnk():
                raise SystemExit(f"unsafe archive member: {member.name}")
            if name.parts[0] not in ("scripts", "nselib", "LICENSE"):
                continue
            target = destination.joinpath(*name.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                continue
            target.write_bytes(source.read())


def copy_source(source, destination):
    def ignore(directory, names):
        skipped = {".git", "tests", "node_modules", "__pycache__"}
        return [name for name in names if name in skipped or name.endswith(".zip")]
    shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)


def copy_license(source, destination, label):
    for pattern in ("LICENSE*", "COPYING*"):
        for path in source.glob(pattern):
            if path.is_file():
                destination.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination / f"{label}-{path.name}")
                return path


def source_commit(source):
    try:
        return run(["git", "-C", str(source), "rev-parse", "HEAD"])
    except SystemExit:
        return None


def metadata_rows(paths, source, library, fallback):
    rows = []
    for path in paths:
        row = script_metadata(path, source, library, fallback)
        row["license_evidence"] = "script header" if row["license"] not in ("unknown", fallback) else "source fallback"
        rows.append(row)
    return rows


def build(source_root, destination, update=False, allow_commit_mismatch=False):
    source_root = Path(source_root).expanduser().resolve()
    destination = Path(destination).expanduser().resolve()
    official = source_root / "nmap-official"
    if not (official / "scripts").is_dir():
        raise SystemExit(f"official scripts missing under {official}")
    head = source_commit(official)
    if head and not head.startswith(OFFICIAL_COMMIT) and not allow_commit_mismatch:
        raise SystemExit(f"official commit is {head}, expected {OFFICIAL_COMMIT}; use --allow-commit-mismatch")
    if destination.exists():
        if not update:
            raise SystemExit(f"{destination} exists; pass --update to rebuild")
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    (destination / "LICENSES").mkdir()

    with tempfile.TemporaryDirectory(prefix="phronesis-nse-") as temporary:
        if (official / ".git").exists():
            archive = Path(temporary) / "official.tar"
            run(["git", "-C", str(official), "archive", "--format=tar", "--output", str(archive),
                 OFFICIAL_COMMIT, "scripts", "nselib", "LICENSE"])
            safe_extract(archive, destination)
        else:
            # Archive sources have no .git; copy the verified tree instead.
            for name in ("scripts", "nselib"):
                if (official / name).is_dir():
                    shutil.copytree(official / name, destination / name)
            if (official / "LICENSE").is_file():
                shutil.copy2(official / "LICENSE", destination / "LICENSE")
        license_path = destination / "LICENSE"
        if license_path.is_file():
            shutil.move(str(license_path), destination / "LICENSES" / "nmap-NPSL.txt")

    official_ids = {path.stem for path in (destination / "scripts").glob("*.nse")}
    rows = metadata_rows(sorted((destination / "scripts").glob("*.nse"), key=lambda p: p.stem),
                         "nmap-official", destination, "NPSL-0.95")
    added_ids = set(official_ids)
    duplicates = []
    sources_meta = {
        "nmap-official": {"url": OFFICIAL_URL, "commit": OFFICIAL_COMMIT,
                          "version": OFFICIAL_VERSION, "license": "NPSL-0.95"},
    }
    for label, folder, url, fallback in COMMUNITY:
        origin = source_root / folder
        if not origin.is_dir():
            continue
        copied = destination / "sources" / label
        copy_source(origin, copied)
        lic = copy_license(copied, destination / "LICENSES", label)
        sources_meta[label] = {"url": url, "commit": source_commit(origin), "license": fallback,
                               "license_file": lic.name if lic else None}
        for path in sorted(copied.rglob("*.nse"), key=lambda p: p.as_posix()):
            script_id = path.stem
            if not VALID_ID.fullmatch(script_id):
                duplicates.append({"script_id": script_id, "source": label, "reason": "invalid id"})
                continue
            if script_id in added_ids:
                duplicates.append({"script_id": script_id, "source": label,
                                   "reason": "duplicate of " + ("official" if script_id in official_ids else "community")})
                continue
            target = destination / "community" / label / "scripts" / f"{script_id}.nse"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            row = script_metadata(target, label, destination, fallback)
            row["license_evidence"] = "source LICENSE" if lic else "no LICENSE in source"
            rows.append(row)
            added_ids.add(script_id)
        if label == "cldrn":
            nselib = copied / "nselib"
            if nselib.is_dir():
                for path in sorted(nselib.rglob("*"), key=lambda p: p.as_posix()):
                    if not path.is_file():
                        continue
                    relative = path.relative_to(nselib)
                    target = destination / "nselib" / relative
                    if not target.exists():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(path, target)

    rows.sort(key=lambda row: row["script_id"])
    catalog = destination / "catalog.jsonl"
    catalog.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                               for row in rows), encoding="utf-8")
    write_script_db(destination, rows)
    legacy = destination.parent / "data" / "nse-catalog.jsonl"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(catalog, legacy)

    files = []
    for base in ("scripts", "nselib", "community", "sources", "LICENSES"):
        root = destination / base
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*"), key=lambda p: p.as_posix()):
            if path.is_file():
                files.append({"path": path.relative_to(destination).as_posix(),
                              "sha256": hash_file(path)})
    for name in ("script.db",):
        path = destination / name
        if path.is_file():
            files.append({"path": name, "sha256": hash_file(path)})
    manifest = {
        "schema": 1,
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": sources_meta,
        "counts": {
            "official_scripts": len(official_ids),
            "community_scripts": len(rows) - len(official_ids),
            "scripts": len(rows),
            "files": len(files),
            "default_safe": sum(bool(row.get("default_safe")) for row in rows),
            "community_duplicates": len(duplicates),
        },
        "duplicates": duplicates,
        "files": files,
        "catalog_sha256": hash_file(catalog),
    }
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_notices(destination, sources_meta, duplicates)
    verify_library(destination, catalog)
    return manifest


def write_script_db(destination, rows):
    lines = ["-- This file was automatically generated by Phronesis."]
    for row in rows:
        if row.get("source") != "nmap-official":
            continue
        categories = ", ".join(f'"{value}"' for value in row.get("categories", []))
        lines.append(f'Entry {{ filename = "{row["script_id"]}.nse", categories = {{ {categories} }} }}')
    (destination / "script.db").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_notices(destination, sources_meta, duplicates):
    lines = [
        "# Third-party notices",
        "",
        "Cette bibliothèque contient des scripts NSE de plusieurs sources. Chaque script conserve sa licence et son en-tête d'origine.",
        "",
        "| Source | Dépôt | Commit | Licence |",
        "|---|---|---|---|",
    ]
    for label, meta in sources_meta.items():
        lines.append(f"| {label} | {meta.get('url', '')} | `{meta.get('commit') or 'n/a'}` | {meta.get('license', 'unknown')} |")
    lines += [
        "",
        "Les scripts officiels Nmap sont sous Nmap Public Source License 0.95. Le texte complet est dans `LICENSES/nmap-NPSL.txt`.",
        "Les collections sans fichier LICENSE sont signalées `unlicensed`. Leur redistribution n'est pas vérifiée.",
        "Les scripts marqués `external` envoient des données à un service tiers. Ils ne sont jamais choisis automatiquement.",
        "",
        f"Doublons conservés dans `sources/` mais non chargés : {len(duplicates)}.",
        "",
        "Aucun script n'a été exécuté pendant la construction de la bibliothèque.",
    ]
    (destination / "THIRD_PARTY_NOTICES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    readme = [
        "# Bibliothèque NSE incluse",
        "",
        "Scripts officiels Nmap 7.992 et collections locales, prêts pour `NMAPDIR`.",
        "",
        "- `scripts/` : scripts officiels uniques, chargeables par identifiant.",
        "- `nselib/` : modules officiels 7.992 et ajouts cldrn uniques.",
        "- `community/` : ajouts uniques des collections, jamais choisis automatiquement.",
        "- `sources/` : copies complètes des collections et doublons, pour la provenance.",
        "- `catalog.jsonl` : catalogue utilisé par `phronesis` et `nmap_select.py`.",
        "- `manifest.json` : empreintes SHA-256 et provenance.",
        "",
        "Le pool par défaut de `phronesis` ne contient que les scripts officiels `safe`, `default`, `discovery` et `version`.",
        "Les scripts community, `external`, `intrusive`, `brute`, `exploit`, `dos` et personnels demandent `--scripts` ou `--allow-risky`.",
        "",
        "Vérification : `python tools/build_nse_library.py --check`.",
    ]
    (destination / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    excluded = destination / "EXCLUDED.md"
    excluded.write_text(
        "# Éléments non chargés\n\n"
        "Les fichiers `.git`, les fixtures de test et les archives ne sont pas copiés dans la bibliothèque.\n"
        "Les scripts en doublon restent dans `sources/` pour la provenance mais ne sont pas exposés au sélecteur.\n",
        encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(Path("D:/nse-scripts") if os.name == "nt" else Path.home() / "nse-scripts"))
    parser.add_argument("--dest", default=str(ROOT / "nse-library"))
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--allow-commit-mismatch", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    destination = Path(args.dest)
    if args.check:
        result = verify_library(destination)
        print(json.dumps(result, indent=2))
        return
    manifest = build(args.source, destination, args.update, args.allow_commit_mismatch)
    print(json.dumps(manifest["counts"], indent=2))


if __name__ == "__main__":
    main()
"""Local NSE library update with lock, staging, backup and rollback.

Also supports a pinned source registry (nseft-sources.json): local directories
or archives verified against a pinned SHA-256, with license gating, optional
Ed25519 signature verification and download only when --online is explicit.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import time
from pathlib import Path, PurePosixPath

from .library import hash_file, verify_library

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_REGISTRY_KEYS = {"schema", "sources"}
_SOURCE_KEYS = {"name", "kind", "path", "url", "sha256", "license",
                "review_status", "allowed_paths", "target_dir", "signature", "public_key"}
_SOURCE_REQUIRED = {"name", "kind", "license", "review_status", "allowed_paths"}
_SHA_RE = re.compile(r"[0-9a-fA-F]{64}")
GATED_LICENSES = ("none", "unknown")
MAX_FILES = 20000
EXTRACT_CAP = 256 * 1024 * 1024
DOWNLOAD_CAP = 64 * 1024 * 1024


def _lock_path(library):
    return Path(library).parent / ".phronesis-update.lock"


def _backup_root(library):
    return Path(library).parent / ".backups"


def _latest_backup(library):
    root = _backup_root(library)
    if not root.is_dir():
        return None
    backups = sorted((path for path in root.iterdir() if path.is_dir()), key=lambda p: p.name)
    return backups[-1] if backups else None


def _commit(staging, library, summary, as_json=True):
    """Swap a verified staging library into place with lock + backup + rollback."""
    library = Path(library)
    lock = _lock_path(library)
    lock.write_text(f"{os.getpid()} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n",
                    encoding="utf-8")
    backup = _backup_root(library) / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    backup.parent.mkdir(parents=True, exist_ok=True)
    moved = False
    try:
        if library.exists():
            library.rename(backup)
            moved = True
        shutil.copytree(staging, library)
    except Exception:
        if library.exists() and moved:
            shutil.rmtree(library)
        if moved and backup.exists():
            backup.rename(library)
        raise
    finally:
        lock.unlink(missing_ok=True)
    summary["backup"] = str(backup) if moved else None
    _emit(summary, as_json)
    return summary


def _emit(payload, as_json):
    if not as_json:
        for entry in payload.get("sources", []):
            print(f"[update] {entry['source']}: {entry['status']}")
    print(json.dumps(payload, indent=2))


def check(library):
    result = verify_library(library)
    print(json.dumps({"library": str(library), **result}, indent=2))
    return 0


def update_from_dir(source_root, library, dry_run=False):
    library = Path(library).resolve()
    source_root = Path(source_root).expanduser().resolve()
    if not (source_root / "nmap-official" / "scripts").is_dir():
        raise ValueError(f"source NSE incomplete: {source_root}")
    lock = _lock_path(library)
    if lock.exists() and not dry_run:
        raise ValueError(f"update lock already held: {lock}")
    with tempfile.TemporaryDirectory(prefix="phronesis-update-") as temporary:
        staging = Path(temporary) / "nse-library"
        from tools.build_nse_library import build
        manifest = build(source_root, staging, update=True)
        verify_library(staging)
        summary = {"source": str(source_root), "library": str(library),
                   "dry_run": dry_run, "counts": manifest["counts"]}
        if dry_run:
            print(json.dumps(summary, indent=2))
            return 0
        _commit(staging, library, summary)
        return 0


def load_registry(path):
    """Read and strictly validate a source registry file (schema 1)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("registry: top level must be an object")
    unknown = set(data) - _REGISTRY_KEYS
    if unknown:
        raise ValueError(f"registry: unknown keys: {sorted(unknown)}")
    if data.get("schema") != 1:
        raise ValueError("registry: unsupported schema (expected 1)")
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("registry: 'sources' must be a non-empty list")
    names = set()
    for index, source in enumerate(sources):
        label = f"registry source[{index}]"
        if not isinstance(source, dict):
            raise ValueError(f"{label}: must be an object")
        unknown = set(source) - _SOURCE_KEYS
        if unknown:
            raise ValueError(f"{label}: unknown keys: {sorted(unknown)}")
        missing = _SOURCE_REQUIRED - set(source)
        if missing:
            raise ValueError(f"{label}: missing keys: {sorted(missing)}")
        name = source["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError(f"{label}: bad or duplicate name")
        names.add(name)
        label = f"source {name}"
        if source["kind"] not in ("local", "archive"):
            raise ValueError(f"{label}: kind must be 'local' or 'archive'")
        if source["kind"] == "local" and not isinstance(source.get("path"), str):
            raise ValueError(f"{label}: local source needs a path")
        sha = source.get("sha256")
        if sha is not None and (not isinstance(sha, str) or not _SHA_RE.fullmatch(sha)):
            raise ValueError(f"{label}: sha256 must be null or 64 hex characters")
        for value, key in ((source["license"], "license"), (source["review_status"], "review_status")):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{label}: {key} must be a non-empty string")
        allowed = source["allowed_paths"]
        if not isinstance(allowed, list) or not allowed or not all(isinstance(p, str) and p for p in allowed):
            raise ValueError(f"{label}: allowed_paths must be a non-empty list of paths")
        for entry in allowed:
            parts = PurePosixPath(entry.replace("\\", "/")).parts
            if (entry.startswith(("/", "\\")) or ".." in parts
                    or (parts and parts[0].endswith(":"))):
                raise ValueError(f"{label}: unsafe allowed_paths entry: {entry}")
        target = source.get("target_dir")
        if target is not None and (not isinstance(target, str) or not target
                                   or "/" in target or "\\" in target or ".." in target):
            raise ValueError(f"{label}: target_dir must be a plain directory name")
        if bool(source.get("signature")) != bool(source.get("public_key")):
            raise ValueError(f"{label}: signature and public_key must be declared together")
    return data


def _download(url, destination_dir):
    import urllib.request
    target = Path(destination_dir) / "download.archive"
    with urllib.request.urlopen(url, timeout=60) as response:
        with target.open("wb") as out:
            total = 0
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > DOWNLOAD_CAP:
                    raise ValueError(f"download exceeds {DOWNLOAD_CAP} byte cap: {url}")
                out.write(chunk)
    return target


def _verify_signature(archive_path, signature_path, public_key_hex):
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        raise ValueError("source declares a signature but 'cryptography' is not "
                         "installed - refusing to proceed (fail closed)")
    try:
        public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
        public_key.verify(Path(signature_path).read_bytes(), Path(archive_path).read_bytes())
    except ValueError as exc:
        raise ValueError(f"signature verification failed for {archive_path}: {exc}")
    except Exception as exc:
        raise ValueError(f"signature verification failed for {archive_path}")


def _extract_archive(archive_path, destination, allowed_paths):
    """Extract allowed tar members into destination with traversal + size caps."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    allowed = [PurePosixPath(entry) for entry in allowed_paths]
    allow_all = any(not entry.parts for entry in allowed)  # "." means unrestricted
    pending = []
    with tarfile.open(archive_path) as archive:
        members = []
        for member in archive.getmembers():
            if not member.isfile():
                continue
            name = PurePosixPath(member.name)
            if name.is_absolute() or ".." in name.parts or (name.parts and name.parts[0].endswith(":")):
                raise ValueError(f"unsafe archive member: {member.name}")
            members.append((name, member))
        # GitHub tarballs wrap everything in one <repo>-<ref>/ directory. Strip it
        # before allowed-path matching, otherwise "scripts/..." never matches.
        top = {name.parts[0] for name, _ in members if name.parts}
        strip = bool(top) and len(top) == 1 and not allow_all and not any(
            entry.parts and entry.parts[0] in top for entry in allowed)
        for name, member in members:
            if strip and name.parts:
                name = PurePosixPath(*name.parts[1:])
            if not name.parts:
                continue
            if not allow_all and not any(name.parts[:len(entry.parts)] == entry.parts
                                         for entry in allowed):
                continue
            pending.append((name, member))
        if len(pending) > MAX_FILES:
            raise ValueError(f"archive exceeds {MAX_FILES} file cap")
        total = 0
        for name, member in pending:
            if not name.parts:
                continue
            target = destination.joinpath(*name.parts)
            if not target.resolve().is_relative_to(destination.resolve()):
                raise ValueError(f"unsafe archive member: {member.name}")
            total += member.size
            if total > EXTRACT_CAP:
                raise ValueError(f"archive exceeds {EXTRACT_CAP} byte extraction cap")
            source = archive.extractfile(member)
            if source is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with target.open("wb") as out:
                while True:
                    chunk = source.read(65536)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > EXTRACT_CAP:
                        raise ValueError("archive member exceeds extraction cap")
                    out.write(chunk)


def update_from_registry(registry, library, source=None, dry_run=False, strict_license=False,
                         force=False, archive=None, online=False, as_json=True):
    """Build and install the library from pinned registry sources. No network unless online=True."""
    library = Path(library).resolve()
    sources = registry["sources"]
    explicit = bool(source and source != "all")
    if explicit:
        selected = [item for item in sources if item["name"] == source]
        if not selected:
            raise ValueError(f"unknown source: {source}")
    else:
        selected = sources
    if archive is not None and len(selected) != 1:
        raise ValueError("--archive applies to exactly one source; pass --source NAME")
    lock = _lock_path(library)
    if lock.exists() and not dry_run:
        raise ValueError(f"update lock already held: {lock}")
    results = []
    with tempfile.TemporaryDirectory(prefix="phronesis-update-") as temporary:
        staging_root = Path(temporary) / "sources"
        staging_lib = Path(temporary) / "nse-library"
        prepared = {}
        for item in selected:
            name = item["name"]
            license_id = item["license"].lower()
            entry = {"source": name, "status": "ok"}
            if license_id in GATED_LICENSES:
                if strict_license:
                    raise ValueError(f"source {name}: license '{item['license']}' blocked by --strict-license")
                entry["license_override"] = "warned-unlicensed"
                print(f"[WARN] source {name}: license '{item['license']}' - included with notice; "
                      f"use --strict-license to block", file=sys.stderr)
            target_dir = item.get("target_dir") or Path(item.get("path") or name).name
            if target_dir in prepared:
                # the shipped registry keeps both a local and a tarball variant of
                # nmap-official; only the first one wins unless --source names it.
                if not explicit:
                    entry["status"] = "skipped-duplicate-target"
                    results.append(entry)
                    continue
                raise ValueError(f"sources {prepared[target_dir]} and {name} both map to {target_dir}")
            prepared[target_dir] = name
            destination = staging_root / target_dir
            if item["kind"] == "local":
                origin = Path(item["path"]).expanduser().resolve()
                if not origin.is_dir():
                    raise ValueError(f"source {name}: local path missing: {origin}")
                shutil.copytree(origin, destination)
            else:
                archive_path = Path(archive).resolve() if archive else None
                if archive_path is None:
                    if not online:
                        raise ValueError(f"source {name}: offline and no --archive given "
                                         f"(pass --online or --archive PATH)")
                    if not item.get("url"):
                        raise ValueError(f"source {name}: archive source without url")
                    archive_path = _download(item["url"], temporary)
                if item.get("sha256"):
                    actual = hash_file(archive_path)
                    if actual != item["sha256"]:
                        raise ValueError(f"source {name}: SHA-256 mismatch "
                                         f"(pinned {item['sha256']}, got {actual})")
                    entry["sha256"] = "verified"
                elif force:
                    entry["sha256"] = "not pinned (forced)"
                    print(f"[WARN] source {name}: no pinned sha256 - accepted via --force", file=sys.stderr)
                else:
                    raise ValueError(f"source {name}: no pinned sha256 - refusing (use --force)")
                if item.get("signature"):
                    _verify_signature(archive_path, item["signature"], item["public_key"])
                    entry["signature"] = "verified"
                else:
                    entry["signature"] = "none declared (SHA-256 only)"
                _extract_archive(archive_path, destination, item["allowed_paths"])
            results.append(entry)
        if not prepared:
            _emit({"library": str(library), "dry_run": dry_run, "sources": results,
                   "counts": None}, as_json)
            return 0
        if not (staging_root / "nmap-official" / "scripts").is_dir():
            raise ValueError("registry update needs the nmap-official source "
                             "(the library build is anchored on it)")
        from tools.build_nse_library import build
        manifest = build(staging_root, staging_lib, update=True)
        verify_library(staging_lib)
        summary = {"library": str(library), "dry_run": dry_run,
                   "sources": results, "counts": manifest["counts"]}
        if dry_run:
            _emit(summary, as_json)
            return 0
        _commit(staging_lib, library, summary, as_json)
        return 0


def rollback(library):
    library = Path(library).resolve()
    backup = _latest_backup(library)
    if backup is None:
        raise ValueError("no backup available")
    verify_library(backup)
    failed = library.parent / (library.name + ".failed")
    if failed.exists():
        shutil.rmtree(failed)
    if library.exists():
        library.rename(failed)
    backup.rename(library)
    shutil.rmtree(failed, ignore_errors=True)
    print(json.dumps({"restored": str(library), "backup": str(backup)}, indent=2))
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="phronesis update-db")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--source-dir", default="D:/nse-scripts" if os.name == "nt" else "~/nse-scripts")
    parser.add_argument("--library", default=str(ROOT / "nse-library"))
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--registry", metavar="FILE",
                        help="pinned source registry (default repo root: nseft-sources.json)")
    parser.add_argument("--source", default="all", metavar="NAME|all",
                        help="registry source to update (default all)")
    parser.add_argument("--archive", metavar="PATH",
                        help="pre-downloaded archive for a single archive-kind source")
    parser.add_argument("--online", action="store_true",
                        help="allow urllib download from the pinned URL (never implicit)")
    parser.add_argument("--offline", action="store_true",
                        help="explicit default: no network access")
    parser.add_argument("--strict-license", action="store_true",
                        help="fail instead of skip on sources with no/unknown license")
    parser.add_argument("--force", action="store_true",
                        help="accept unpinned sha256 and unlicensed sources")
    parser.add_argument("--json", action="store_true", dest="json_output",
                        help="machine-only JSON output (no status lines)")
    args = parser.parse_args(argv)
    try:
        if args.check:
            return check(args.library)
        if args.rollback:
            return rollback(args.library)
        if args.registry:
            registry = load_registry(args.registry)
            return update_from_registry(registry, args.library, source=args.source,
                                        dry_run=args.dry_run, strict_license=args.strict_license,
                                        force=args.force, archive=args.archive,
                                        online=args.online and not args.offline,
                                        as_json=args.json_output)
        return update_from_dir(args.source_dir, args.library, args.dry_run)
    except (ValueError, OSError) as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 1

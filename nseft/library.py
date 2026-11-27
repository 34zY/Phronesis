"""NSE library layout, catalog and script metadata.

The bundled library is optional: every helper falls back to the legacy
`NSE_SCRIPTS` directory or a catalog file when `nse-library/` is absent.
"""
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RISKY_CATEGORIES = frozenset({"intrusive", "brute", "dos", "exploit", "malware", "fuzzer"})
EXTERNAL_CATEGORY = "external"
DEFAULT_CATEGORIES = frozenset({"safe", "default", "discovery", "version", "vuln", "auth", "info"})
REQUIRED_CATALOG_FIELDS = ("script_id", "script_sha256", "description")

_OUTPUT_RE = re.compile(r"@output\s+(.*?)(?=\n\s*--\s*[@]|\Z)", re.S)
_SUMMARY_RE = re.compile(r"description\s*=\s*\[\[(.*?)\]\]", re.S)
_CATEGORIES_RE = re.compile(r"categories\s*=\s*\{([^}]*)\}")
_LICENSE_RE = re.compile(r'license\s*=\s*"([^"]+)"')
_BSD_MARKERS = ("redistribution and use in source and binary forms", "bsd")


def hash_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collapse(value):
    return re.sub(r"\s+", " ", value or "").strip()


def parse_output_description(text):
    """Exact extraction used by the wrapper and the model prompt."""
    match = _OUTPUT_RE.search(text)
    return collapse(match.group(1))[:200] if match else ""


def parse_summary(text):
    match = _SUMMARY_RE.search(text)
    return collapse(match.group(1))[:160] if match else ""


def parse_categories(text):
    match = _CATEGORIES_RE.search(text)
    if not match:
        return []
    values = []
    for item in match.group(1).split(","):
        value = item.strip().strip("\"'")
        if value and value not in values:
            values.append(value)
    return values


def parse_license(text, fallback="unknown"):
    match = _LICENSE_RE.search(text)
    if match:
        value = match.group(1).strip()
        if "same as nmap" in value.lower():
            return "NPSL-0.95"
        return value
    lowered = text[:4000].lower()
    if any(marker in lowered for marker in _BSD_MARKERS):
        return "BSD-2-Clause"
    return fallback


def is_risky(categories):
    return bool(set(categories) & RISKY_CATEGORIES)


def is_external(categories):
    return EXTERNAL_CATEGORY in categories


def default_safe(categories):
    """True when a script may be auto-selected without an explicit override."""
    values = set(categories)
    if not values or is_risky(values) or is_external(values):
        return False
    return bool(values & DEFAULT_CATEGORIES)


def script_metadata(path, source="nmap-official", library_root=None, license_fallback="NPSL-0.95"):
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    categories = parse_categories(text)
    summary = parse_summary(text)
    description = parse_output_description(text) or summary or path.stem
    root = Path(library_root) if library_root else path.parent
    try:
        relative = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        relative = path.name
    risk = sorted(set(categories) & RISKY_CATEGORIES)
    if is_external(categories):
        risk.append(EXTERNAL_CATEGORY)
    return {
        "script_id": path.stem,
        "script_sha256": hash_file(path),
        "description": description,
        "summary": summary,
        "categories": categories,
        "risk": sorted(set(risk)),
        "source": source,
        "license": parse_license(text, license_fallback),
        "default_safe": default_safe(categories),
        "auto_allowed": source == "nmap-official" and default_safe(categories),
        "path": relative,
    }


def resolve_library(datadir=None):
    """Return the bundled library root when it contains scripts/ and nselib/."""
    candidates = []
    if datadir:
        candidates.append(Path(datadir))
    if os.environ.get("PHRONESIS_NSE_LIBRARY"):
        candidates.append(Path(os.environ["PHRONESIS_NSE_LIBRARY"]))
    candidates.extend((ROOT / "nse-library", Path.cwd() / "nse-library"))
    for candidate in candidates:
        candidate = candidate.expanduser().resolve()
        if (candidate / "scripts").is_dir():
            return candidate
    return None


def legacy_scripts_dir():
    default = "D:/nse-scripts/nmap-official/scripts" if os.name == "nt" else "~/nse-scripts/nmap-official/scripts"
    return Path(os.environ.get("NSE_SCRIPTS", default)).expanduser()


def load_catalog(path=None, library=None):
    """Load a committed catalog, or build one in memory without writing files."""
    if path:
        catalog = Path(path)
        if catalog.is_file():
            return _read_catalog(catalog)
    if library:
        catalog = Path(library) / "catalog.jsonl"
        if catalog.is_file():
            return _read_catalog(catalog)
        return _build_catalog(Path(library) / "scripts", Path(library), "nmap-official")
    legacy = legacy_scripts_dir()
    if legacy.is_dir():
        return _build_catalog(legacy, legacy.parent, "nmap-official")
    return []


def _read_catalog(path):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        for field in REQUIRED_CATALOG_FIELDS:
            if not isinstance(row.get(field), str) or not row[field]:
                raise ValueError(f"{path}:{number}: missing or invalid {field}")
        row.setdefault("categories", [])
        row.setdefault("risk", [])
        row.setdefault("source", "nmap-official")
        row.setdefault("default_safe", default_safe(row["categories"]))
        row.setdefault("auto_allowed", row["source"] == "nmap-official" and row["default_safe"])
        row.setdefault("summary", "")
        row.setdefault("license", "unknown")
        rows.append(row)
    return rows


def _build_catalog(scripts_dir, library_root, source):
    rows = []
    for path in sorted(Path(scripts_dir).rglob("*.nse")):
        rows.append(script_metadata(path, source, library_root))
    return rows


def verify_library(library, catalog_path=None):
    """Check manifest hashes, catalog integrity and unique script IDs."""
    library = Path(library)
    manifest_path = library / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != 1 or not isinstance(manifest.get("files"), list):
        raise ValueError("unsupported library manifest")
    for entry in manifest["files"]:
        path = library / entry["path"]
        if not path.is_file():
            raise ValueError(f"missing library file: {entry['path']}")
        if hash_file(path) != entry["sha256"]:
            raise ValueError(f"hash mismatch: {entry['path']}")
    catalog_path = Path(catalog_path) if catalog_path else library / "catalog.jsonl"
    rows = _read_catalog(catalog_path)
    if not rows:
        raise ValueError("empty catalog")
    ids = [row["script_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate script IDs in catalog")
    for row in rows:
        script = library / row["path"]
        if not script.is_file():
            raise ValueError(f"catalog points to missing script: {row['path']}")
        if hash_file(script) != row["script_sha256"]:
            raise ValueError(f"catalog hash mismatch: {row['path']}")
    script_db = library / "script.db"
    if script_db.is_file():
        db_ids = set(re.findall(r'"([^"]+\.nse)"', script_db.read_text(encoding="utf-8", errors="replace")))
        db_stems = {Path(value).stem for value in db_ids}
        official = {row["script_id"] for row in rows if row.get("source") == "nmap-official"}
        missing = official - db_stems
        if missing:
            raise ValueError(f"script.db missing {len(missing)} official scripts")
    if manifest.get("catalog_sha256") and hash_file(catalog_path) != manifest["catalog_sha256"]:
        raise ValueError("catalog hash mismatch against manifest")
    return {"scripts": len(rows), "files": len(manifest["files"])}


def catalog_by_id(rows):
    return {row["script_id"]: row for row in rows}
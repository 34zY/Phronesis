"""User-provided NSE script overlay.

The overlay lives outside nse-library/. It is indexed in memory or written to a
personal catalog, and safety flags are always recomputed.
"""
import json
from pathlib import Path

from .library import default_safe, script_metadata


def personal_rows(root, include_undocumented=False):
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"personal directory not found: {root}")
    rows = []
    for path in sorted(root.rglob("*.nse")):
        text = path.read_text(encoding="utf-8", errors="replace")
        row = script_metadata(path, "personal", None, "unlicensed")
        documented = bool(row.get("summary")) or "--" in row.get("description", "") or "@output" in text
        row["documented"] = documented
        row["path"] = str(path)
        row["review_status"] = "unreviewed"
        row["license_evidence"] = "header" if row.get("license") != "unlicensed" else "none"
        sidecar = path.with_suffix(".json")
        if sidecar.is_file() and sidecar.stat().st_size <= 16 * 1024:
            extra = json.loads(sidecar.read_text(encoding="utf-8-sig"))
            for key in ("description", "summary", "services", "families",
                        "prerequisites", "required_arguments", "license"):
                if key in extra:
                    row[key] = extra[key]
            documented = bool(row.get("description")) or bool(row.get("summary")) or documented
            row["documented"] = documented
        row["auto_allowed"] = bool(documented or include_undocumented) and default_safe(row["categories"])
        if row.get("risk"):
            row["auto_allowed"] = False
        haystack = " ".join([str(row.get("description", "")), str(row.get("summary", "")),
                             " ".join(row.get("categories", []))]).lower()
        inferred = []
        for family, words in {
            "http": ("http", "web", "nginx", "apache"),
            "ssh": ("ssh", "openssh"),
            "ftp": ("ftp",),
            "smtp": ("smtp", "mail"),
            "redis": ("redis",),
            "mysql": ("mysql", "mariadb"),
            "postgresql": ("postgres", "pgsql"),
            "domain": ("dns", "domain", "cname"),
            "mongodb": ("mongo",),
            "memcached": ("memcached",),
            "microsoft-ds": ("smb", "samba"),
            "snmp": ("snmp",),
        }.items():
            if any(word in haystack for word in words):
                inferred.append(family)
        row.setdefault("families", inferred)
        rows.append(row)
    return rows


def merge_catalogs(official, personal, overrides=False):
    merged = {row["script_id"]: dict(row) for row in official}
    diagnostics = []
    for row in personal:
        sid = row["script_id"]
        if sid in merged and not overrides:
            duplicate = dict(row)
            duplicate["auto_allowed"] = False
            duplicate["shadowed_by"] = merged[sid].get("source", "nmap-official")
            diagnostics.append({"script_id": sid, "reason": "duplicate",
                                "shadowed_by": duplicate["shadowed_by"]})
            continue
        merged[sid] = dict(row)
    return list(merged.values()), diagnostics


def index_personal(root, output, include_undocumented=False):
    rows = personal_rows(root, include_undocumented)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                              for row in rows), encoding="utf-8")
    return {"scripts": len(rows), "output": str(output)}
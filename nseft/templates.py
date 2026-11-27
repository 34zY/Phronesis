"""Data-only YAML/JSON templates that adjust candidate ranking."""
import fnmatch
import json
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

MAX_FILE = 64 * 1024
MAX_TEMPLATES = 100
ALLOWED_WHEN = {"port", "protocol", "service", "product", "version", "tunnel",
                "findings", "done", "not_done"}
ALLOWED_APPLY = {"scripts", "add", "exclude", "logit_boost", "stop_boost", "stop"}


def _load(path):
    if path.suffix.lower() in (".yaml", ".yml"):
        if yaml is None:
            raise ValueError("PyYAML is required for YAML templates")
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))


def load_templates(paths):
    paths = [Path(path) for path in paths]
    files = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob("*.yaml")) + sorted(path.glob("*.yml")) + sorted(path.glob("*.json")))
        elif path.is_file():
            files.append(path)
    if len(files) > MAX_TEMPLATES:
        raise ValueError(f"too many templates: {len(files)}")
    templates, ids = [], set()
    for path in files:
        if path.stat().st_size > MAX_FILE:
            raise ValueError(f"template too large: {path}")
        data = _load(path)
        if not isinstance(data, dict) or data.get("schema") != 1:
            raise ValueError(f"unsupported template schema: {path}")
        template_id = data.get("id")
        if not isinstance(template_id, str) or not template_id or template_id in ids:
            raise ValueError(f"missing or duplicate template id: {path}")
        when = data.get("when")
        apply = data.get("apply")
        if not isinstance(when, dict) or not when or set(when) - ALLOWED_WHEN:
            raise ValueError(f"invalid when block: {path}")
        if not isinstance(apply, dict) or not apply or set(apply) - ALLOWED_APPLY:
            raise ValueError(f"invalid apply block: {path}")
        ids.add(template_id)
        templates.append({"id": template_id, "path": str(path), **data})
    return templates


def _match_value(value, pattern):
    if isinstance(pattern, list):
        return any(_match_value(value, item) for item in pattern)
    return fnmatch.fnmatchcase(str(value).lower(), str(pattern).lower())


def _match_port(port, pattern):
    values = pattern if isinstance(pattern, list) else [pattern]
    for value in values:
        if value == "any":
            return True
        if isinstance(value, int) and port == value:
            return True
        if isinstance(value, str):
            if value.isdigit() and port == int(value):
                return True
            if "-" in value:
                start, end = value.split("-", 1)
                if start.isdigit() and end.isdigit() and int(start) <= port <= int(end):
                    return True
    return False


def matches(template, state, evidence, done):
    when = template["when"]
    if "port" in when and not _match_port(int(state.get("port", 0)), when["port"]):
        return False
    for key in ("protocol", "service", "product", "version", "tunnel"):
        if key in when and not _match_value(evidence.get(key, ""), when[key]):
            return False
    if "findings" in when:
        lines = evidence.get("evidence") or []
        if not any(_match_value(line, when["findings"]) for line in lines):
            return False
    if "done" in when and any(item not in done for item in when["done"]):
        return False
    if "not_done" in when and any(item in done for item in when["not_done"]):
        return False
    return True


def _matches_id(script_id, patterns):
    values = patterns if isinstance(patterns, list) else [patterns]
    return any(fnmatch.fnmatchcase(script_id, str(pattern)) for pattern in values)


def apply_templates(templates, state, evidence, done, candidates, catalog, allow_add):
    """Return candidates, boosts, forced stop flag, matched template ids."""
    by_id = {row["script_id"]: row for row in catalog}
    current = list(candidates)
    boosts, reasons, matched = {}, {}, []
    forced_stop = False
    for template in templates:
        if not matches(template, state, evidence, done):
            continue
        matched.append(template["id"])
        apply = template["apply"]
        for pattern in apply.get("exclude", []):
            current = [row for row in current if not _matches_id(row["script_id"], pattern)]
        for script_id in apply.get("add", []):
            row = by_id.get(script_id)
            if row and allow_add(row) and all(existing["script_id"] != script_id for existing in current):
                current.append(row)
        script_patterns = apply.get("scripts", [])
        numeric_boost = apply.get("logit_boost", 0.0)
        per_script = numeric_boost if isinstance(numeric_boost, dict) else None
        for row in current:
            delta = 0.0
            if script_patterns and _matches_id(row["script_id"], script_patterns):
                delta += float(numeric_boost) if per_script is None else 0.0
            if per_script:
                for pattern, value in per_script.items():
                    if _matches_id(row["script_id"], pattern):
                        delta += float(value)
            if delta:
                boosts[row["script_id"]] = boosts.get(row["script_id"], 0.0) + delta
                reasons.setdefault(row["script_id"], []).append(template["id"])
        if apply.get("stop"):
            forced_stop = True
    return current, boosts, reasons, forced_stop, matched
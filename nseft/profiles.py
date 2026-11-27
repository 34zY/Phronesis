"""Data-only YAML/JSON profiles that set `phronesis suggest` defaults."""
import json
import math
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

MAX_FILE = 64 * 1024
MAX_TEMPLATES = 100


def _bad(key):
    return f"invalid profile value for {key}"


def _as_int(value, key):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{_bad(key)}: integer expected")
    if value < 1:
        raise ValueError(f"{_bad(key)}: must be >= 1")
    return value


def _as_prob(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{_bad(key)}: number expected")
    if math.isnan(value) or math.isinf(value) or not 0 <= value <= 1:
        raise ValueError(f"{_bad(key)}: must be between 0 and 1")
    return float(value)


def _as_bool(value, key):
    if not isinstance(value, bool):
        raise ValueError(f"{_bad(key)}: bool expected")
    return value


def _as_choice(*options):
    def check(value, key):
        if not isinstance(value, str) or value not in options:
            raise ValueError(f"{_bad(key)}: must be one of {', '.join(options)}")
        return value
    return check


def _as_str(value, key):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{_bad(key)}: non-empty string expected")
    return value


def _as_templates(value, key):
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{_bad(key)}: list of strings expected")
    if len(value) > MAX_TEMPLATES:
        raise ValueError(f"{_bad(key)}: too many templates: {len(value)}")
    return list(value)


PROFILE_KEYS = {
    "templates": _as_templates,
    "top": _as_int,
    "max_candidates": _as_int,
    "top_k": _as_int,
    "min_prob": _as_prob,
    "stop_threshold": _as_prob,
    "format": _as_choice("lines", "table", "jsonl", "commands"),
    "method": _as_choice("sequence", "generative"),
    "all_scripts": _as_bool,
    "allow_risky": _as_bool,
    "allow_external": _as_bool,
    "personal_dir": _as_str,
    "datadir": _as_str,
    "model_dir": _as_str,
    "device": _as_str,
}


def _load(path):
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return None
    if path.suffix.lower() in (".yaml", ".yml"):
        if yaml is None:
            raise ValueError("PyYAML is required for YAML profiles")
        return yaml.safe_load(text)
    return json.loads(text)


def load_profile(path):
    path = Path(path)
    if path.stat().st_size > MAX_FILE:
        raise ValueError(f"profile too large: {path}")
    data = _load(path)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"profile must be a mapping: {path}")
    if "schema" in data and data["schema"] != 1:
        raise ValueError(f"unsupported profile schema: {data['schema']}")
    profile = {}
    for key, value in data.items():
        if key == "schema":
            continue
        if key not in PROFILE_KEYS:
            raise ValueError(f"unknown profile key: {key}")
        profile[key] = PROFILE_KEYS[key](value, key)
    return profile

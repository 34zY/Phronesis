import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_rows(path):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip():
            try:
                row = json.loads(line)
                validate(row)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"{path}:{number}: {exc}") from exc
            rows.append(row)
    if not rows:
        raise ValueError(f"No rows in {path}")
    return rows


def validate(row):
    for key in ("scenario_id", "deployment_family", "state_id", "label_source"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"Missing string: {key}")
    if not isinstance(row.get("state"), dict) or not isinstance(row.get("candidate"), dict):
        raise ValueError("state and candidate must be objects")
    for key in ("script_id", "description", "script_sha256"):
        if not isinstance(row["candidate"].get(key), str) or not row["candidate"][key]:
            raise ValueError(f"Missing candidate.{key}")
    label = row.get("label")
    if not (type(label) is int and label in (0, 1, 2)) and label != "unknown":
        raise ValueError("label must be integer 0/1/2 or unknown")
    status = row.get("observation", {}).get("status")
    if status in ("timeout", "error", "unparsed") and label != "unknown":
        raise ValueError("Failed observations must remain unknown")
    if "teacher_probs" in row:
        import math
        values = row["teacher_probs"]
        if (not isinstance(values, list) or len(values) != 3
                or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in values)
                or abs(sum(values) - 1) > 1e-5):
            raise ValueError("teacher_probs must be three normalized finite probabilities")


def payload(row):
    # Never expose outcome, labels or scenario IDs to the decision model.
    allowed = ("description", "categories", "services", "required_arguments", "prerequisites")
    candidate = {key: row["candidate"][key] for key in allowed if key in row["candidate"]}
    return {"scan_state": row["state"], "candidate": candidate}


def state_key(row):
    return row["scenario_id"] + ":" + row["state_id"]


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def write_rows(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(canonical(row) + "\n" for row in rows), encoding="utf-8")


def prepare(source, output, seed=42, heldout_scripts=()):
    rows = read_rows(source)
    out = Path(output)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Output must be empty; preserve existing split assignments")
    # Union families sharing a scenario or exact model input. Prevent duplicate leakage.
    parent = {r["deployment_family"]: r["deployment_family"] for r in rows}
    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    seen = {}
    labels = {}
    unique, unknown = [], 0
    for row in rows:
        family = row["deployment_family"]
        content = canonical(payload(row))
        for key in ("scenario:" + row["scenario_id"], "input:" + content):
            if key in seen:
                parent[root(family)] = root(seen[key])
            seen[key] = family
        if row["label"] == "unknown":
            unknown += 1
            continue
        if content in labels and labels[content] != row["label"]:
            raise ValueError("Identical model inputs have conflicting labels; fix state/annotations")
        if content not in labels:
            unique.append(row)
            labels[content] = row["label"]
    groups = defaultdict(list)
    for row in unique:
        groups[root(row["deployment_family"])].append(row)
    heldout = set(heldout_scripts)
    heldout_hashes = {r["candidate"]["script_sha256"] for r in rows if r["candidate"]["script_id"] in heldout}
    unseen = {g for g, values in groups.items() if any(r["candidate"]["script_id"] in heldout
        or r["candidate"]["script_sha256"] in heldout_hashes for r in values)}
    available = sorted(set(groups) - unseen)
    if len(available) < 5:
        raise ValueError("Need at least five independent groups after deduplication/holdout")
    random.Random(seed).shuffle(available)
    n = max(1, round(len(available) * .15))
    assignments = {"test": available[:n], "validation": available[n:2*n], "train": available[2*n:]}
    if unseen:
        assignments["unseen_scripts"] = sorted(unseen)
    manifest = {"seed": seed, "source_sha256": digest(source), "unknown_excluded": unknown,
                "duplicates_removed": len(rows) - unknown - len(unique), "splits": {}}
    for split, keys in assignments.items():
        values = [r for key in keys for r in groups[key]]
        if not values:
            raise ValueError(f"Empty {split}")
        path = out / (split + ".jsonl")
        write_rows(path, values)
        manifest["splits"][split] = {"sha256": digest(path), "rows": len(values),
            "groups": sorted(keys), "labels": dict(Counter(str(r["label"]) for r in values))}
    write_json(out / "manifest.json", manifest)
    return manifest


def load_split(directory, split):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    path = directory / (split + ".jsonl")
    if digest(path) != manifest["splits"][split]["sha256"]:
        raise ValueError(f"Modified {split}; rebuild versioned data")
    return read_rows(path)

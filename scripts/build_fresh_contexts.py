"""Contextes RLVR verifies absents du corpus de distillation (data/distill.jsonl).

Regle de fraiche: identite = sha256 du payload modele normalise (etat + candidats
id/description, tries par id), compare a toutes les lignes distillees. Un contexte
dont l'identite apparait dans distill.jsonl est exclu.

Exemple :
  .venv-grpo\\Scripts\\python.exe scripts\\build_fresh_contexts.py
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.data import canonical, digest, payload, write_json, write_rows
from nseft.rlvr import contexts_from

SPLITS = ("train", "validation", "test")
CONTEXT_FIELDS = ("context_id", "scenario_id", "state_id", "deployment_family", "state",
                  "expected_findings", "remaining_time_ms")
ACTION_FIELDS = ("action_id", "candidate", "observed_findings", "duration_ms")


def candidates_for(context):
    """Exactement la liste de candidats de nseft.grpo.dataset() et donc de distill.jsonl."""
    return [{"id": action["action_id"],
             **payload({"state": context["state"], "candidate": action["candidate"]})["candidate"]}
            for action in context["actions"]]


def identity(state, candidates):
    return hashlib.sha256(canonical({"state": state,
                                     "candidates": sorted(candidates, key=lambda c: c["id"])}
                                    ).encode("utf-8")).hexdigest()


def mask_state(state):
    """State with host/port/service and their copies in findings removed."""
    host = str(state.get("host", ""))
    masked = {key: value for key, value in state.items()
              if key not in ("host", "port", "service")}
    for key in ("known_findings", "uncertain_findings"):
        if isinstance(masked.get(key), list):
            values = []
            for item in masked[key]:
                text = re.sub(r"\bport \d+", "port N", str(item))
                text = re.sub(r"\bservice \d+:", "service N:", text)
                text = re.sub(r"\b\d+/tcp\b", "N/tcp", text)
                text = text.replace(host, "")
                text = re.sub(r"\blab50\b|\blab500\b", "lab", text)
                values.append(text)
            masked[key] = values
    return masked


def distill_inputs(path):
    """Identities, states, pairs and host/port/service-masked states."""
    contexts, states, pairs, masked = set(), set(), set(), set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            user = json.loads(json.loads(line)["prompt"][1]["content"])
            state, candidates = user["state"], user["candidates"]
            contexts.add(identity(state, candidates))
            states.add(canonical(state))
            pairs |= {identity(state, [candidate]) for candidate in candidates}
            masked.add(canonical(mask_state(state)))
    return contexts, states, pairs, masked


def distill_identities(path):
    return distill_inputs(path)[0]


def fresh_contexts(contexts, keys):
    """(contextes frais, nombre exclus) ; le tri des candidats ne peut pas tromper le matcher."""
    fresh, excluded = [], 0
    for context in contexts:
        if identity(context["state"], candidates_for(context)) in keys:
            excluded += 1
        else:
            fresh.append(context)
    return fresh, excluded


def fresh_row(context, strength="exact"):
    row = {key: context[key] for key in CONTEXT_FIELDS}
    row["actions"] = [{key: action[key] for key in ACTION_FIELDS} for action in context["actions"]]
    row["fresh_strength"] = strength
    return row


def build(data=ROOT / "data", distill=ROOT / "data" / "distill.jsonl",
          output=ROOT / "data" / "fresh-contexts.jsonl", report=ROOT / "reports" / "fresh-contexts.json"):
    keys, states, pairs, masked = distill_inputs(distill)
    fresh_all, sources = [], {}
    for prepared in sorted(Path(data).glob("rlvr-*/prepared")):
        contexts = [c for split in SPLITS for c in contexts_from(str(prepared), split)]
        fresh, excluded = fresh_contexts(contexts, keys)
        sources[prepared.parent.name] = {"contexts": len(contexts), "in_distill": excluded, "fresh": len(fresh)}
        fresh_all += [(prepared.parent.name, context) for context in fresh]
    by_identity = Counter(identity(context["state"], candidates_for(context)) for _, context in fresh_all)
    strengths = ["near" if canonical(mask_state(context["state"])) in masked else "exact"
                 for _, context in fresh_all]
    write_rows(output, [fresh_row(context, strength)
                        for (_, context), strength in zip(fresh_all, strengths)])
    summary = {
        "distill_rows": sum(1 for line in Path(distill).read_text(encoding="utf-8").splitlines() if line.strip()),
        "distill_unique_identities": len(keys),
        "distill_sha256": digest(distill),
        "matching_rule": "sha256(canonical({state, candidates:[{id,description,categories,services,"
                         "required_arguments,prerequisites}] tries par id})) du contenu user de "
                         "nseft.grpo.prompt_for ; exclusion si l'identite apparait dans distill.jsonl",
        "sources": sources,
        "proof": {
            "distill_states_seen": len(states),
            "distill_state_candidate_pairs_seen": len(pairs),
            "fresh_states_also_seen_in_distill": sum(canonical(c["state"]) in states for _, c in fresh_all),
            "fresh_state_candidate_pairs_also_seen_in_distill":
                sum(identity(c["state"], [x]) in pairs for _, c in fresh_all for x in candidates_for(c)),
        },
        "fresh_contexts": len(fresh_all),
        "fresh_unique_identities": len(by_identity),
        "fresh_duplicate_identities": sum(n - 1 for n in by_identity.values()),
        "fresh_by_deployment_family": dict(Counter(context["deployment_family"] for _, context in fresh_all)),
        "fresh_by_source": dict(Counter(name for name, _ in fresh_all)),
        "fresh_by_strength": dict(Counter(strengths)),
        "near_duplicate_rule": "state masked of host, port, service, findings ports, lab50/lab500; "
                               "a fresh row is 'near' when its masked state equals a distill state",
        "limitations": [
            "rlvr-full, rlvr-augfull et rlvr-full2 portent les memes contextes (reference_sha256 et "
            "episodes_sha256 identiques) et sont couverts a 100% par distill.jsonl ; distill_sft.py ne "
            "lit que rlvr-full2.",
            "6 identites fraiches sont partagees par 2 contextes (paires start/enriched de rlvr-53), "
            "identiques champ pour champ : elles comptent double dans les moyennes et doivent rester "
            "dans le meme split. 19 contextes sont 'near' : meme etat que distill apres masquage "
            "host/port/service, sans recouvrement exact.",
            "Fraiche uniquement vis-a-vis de distill.jsonl (ship/hf) : exports/nse-edge-53/real/synth-v1 "
            "ont etre entraines sur data/processed-53/-real/-synth, dont les manifest sha256 sont ceux "
            "consignes par rlvr-53/real/synth (champ sft_manifest_sha256).",
        ],
    }
    write_json(report, summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    try:
        build()
    except (ValueError, KeyError, FileNotFoundError) as exc:
        raise SystemExit(f"ERROR: {exc}") from exc

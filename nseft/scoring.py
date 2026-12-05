"""Per-candidate scores for the generative Phronesis selector.

Scores are conditional sequence log-probabilities over the supplied candidate
list. They are ranking scores, not validated probabilities.
"""
import copy
import json
import math
from pathlib import Path

from .phronesis import SYSTEM_PROMPT

CALIBRATION = Path(__file__).with_name("calibration.json")
# Largest prompts seen in training (3000 augmented contexts, 214 to 1572 tokens).
TRAINED_MAX_CANDIDATES = 14
TRAINED_MAX_PROMPT_TOKENS = 1572


def report_path(path):
    """Path as written in reports: relative to the repo, never a user's home."""
    path = Path(path).resolve()
    try:
        return path.relative_to(Path(__file__).resolve().parents[1]).as_posix()
    except ValueError:
        return path.name


def in_training_range(candidate_count, prompt_tokens):
    return candidate_count <= TRAINED_MAX_CANDIDATES and prompt_tokens <= TRAINED_MAX_PROMPT_TOKENS


def candidate_target(script_id):
    """Exact assistant target used by the distillation training."""
    return json.dumps({"action": script_id})


def softmax(scores, temperature=1.0):
    if not scores:
        return []
    temperature = max(float(temperature), 1e-6)
    peak = max(scores)
    values = [math.exp((score - peak) / temperature) for score in scores]
    total = sum(values)
    return [value / total for value in values]


def load_calibration(path=None):
    path = Path(path) if path else CALIBRATION
    if not path.is_file():
        return {"temperature": 1.0, "calibrated": False,
                "calibration_scope": "none", "source": None}
    data = json.loads(path.read_text(encoding="utf-8"))
    temperature = float(data.get("temperature", 1.0))
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError(f"invalid calibration temperature: {temperature}")
    return {"temperature": temperature,
            "calibrated": bool(data.get("calibrated", False)),
            "calibration_scope": data.get("calibration_scope", "none"),
            "source": report_path(path)}


def messages_for(state, candidates):
    """Same prompt for sequence scoring, generation and the CLI."""
    user_content = json.dumps({
        "state": state,
        "candidates": [
            {"id": candidate["script_id"], "description": candidate.get("description", "")}
            for candidate in candidates
        ],
        "stop": "STOP",
    }, ensure_ascii=False)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def _target_ids(tokenizer, action):
    ids = tokenizer(candidate_target(action), add_special_tokens=False)["input_ids"]
    ids.append(tokenizer.eos_token_id)
    return ids


def score_candidates(model, tokenizer, state, candidates, temperature=1.0):
    """Return one score per candidate plus STOP, using a cached prompt pass."""
    import torch

    actions = [candidate["script_id"] for candidate in candidates] + ["STOP"]
    messages = messages_for(state, candidates)
    encoded = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=True, return_tensors="pt")
    encoded = {key: value.to(model.device) for key, value in encoded.items()}
    prompt_tokens = int(encoded["input_ids"].shape[-1])
    with torch.inference_mode():
        prompt_out = model(**encoded, use_cache=True)
        base_cache = prompt_out.past_key_values
        last_logits = prompt_out.logits[0, -1].float()
        last_log_probs = torch.log_softmax(last_logits, dim=-1)
        results = []
        for action in actions:
            target = _target_ids(tokenizer, action)
            cache = copy.deepcopy(base_cache)
            input_ids = torch.tensor([target], dtype=torch.long, device=model.device)
            attention = torch.ones((1, prompt_tokens + len(target)), dtype=torch.long,
                                   device=model.device)
            positions = torch.arange(prompt_tokens, prompt_tokens + len(target),
                                     dtype=torch.long, device=model.device)
            out = model(input_ids=input_ids, attention_mask=attention,
                        past_key_values=cache, cache_position=positions, use_cache=False)
            logits = out.logits[0].float()
            score = float(last_log_probs[target[0]])
            for index in range(1, len(target)):
                score += float(torch.log_softmax(logits[index - 1], dim=-1)[target[index]])
            results.append({"script_id": action, "score": score,
                            "tokens": len(target), "prompt_tokens": prompt_tokens})
    probabilities = softmax([row["score"] for row in results], temperature)
    for row, probability in zip(results, probabilities):
        row["probability"] = probability
    return results


# Log-probability handicap on STOP. 0.4.0 weights: margins 0 to 1 give the same decisions on the expert service
# sets (0 wrong STOP); above 0.5, correct STOP on the 124 fresh contexts falls from 7/44 to 0/44. Pass 0 for raw scores.
STOP_MARGIN = 0.5


def rank_candidates(model, tokenizer, state, candidates, temperature=1.0, stop_margin=STOP_MARGIN):
    rows = score_candidates(model, tokenizer, state, candidates, temperature)
    if stop_margin:
        for row in rows:
            if row["script_id"] == "STOP":
                row["score"] -= stop_margin
        for row, probability in zip(rows, softmax([row["score"] for row in rows], temperature)):
            row["probability"] = probability
    ranked = sorted(rows, key=lambda row: row["script_id"])
    ranked.sort(key=lambda row: row["probability"], reverse=True)
    for index, row in enumerate(ranked, 1):
        row["rank"] = index
    return ranked
"""Benchmark the ranked `suggest` path on verified RLVR contexts.

Scores every supplied candidate plus STOP with the shipped Safetensors model,
then reports ranking metrics against the observed oracle action. All numbers
are in-sample: ship/hf was distilled on every RLVR split.

Example:
  .venv-grpo\\Scripts\\python.exe scripts\\benchmark_suggestions.py ^
      --split test --generation
"""
import argparse
import csv
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.phronesis import load_model, parse_action  # noqa: E402
from nseft.rlvr import contexts_from, reward  # noqa: E402
from nseft.scoring import (load_calibration, messages_for, report_path,  # noqa: E402
                           score_candidates, softmax)
from scripts.benchmark_phronesis import cluster_bootstrap, oracle_choice  # noqa: E402

TEMPERATURES = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0, 7.5, 10.0)


def candidates_of(context):
    return [{"script_id": action["action_id"],
             "description": action["candidate"].get("description", "")}
            for action in context["actions"]]


def generate_action(model, tokenizer, state, candidates):
    import torch

    encoded = tokenizer.apply_chat_template(
        messages_for(state, candidates), tokenize=True,
        add_generation_prompt=True, return_tensors="pt").to(model.device)
    length = encoded["input_ids"].shape[-1]
    with torch.inference_mode():
        output = model.generate(**encoded, max_new_tokens=32, do_sample=False,
                                pad_token_id=tokenizer.eos_token_id)
    raw = tokenizer.decode(output[0, length:], skip_special_tokens=True).strip()
    try:
        return parse_action(raw, candidates), "ok"
    except ValueError:
        return None, "invalid"


def collect_rows(model, tokenizer, contexts, cost_weight, generation=False):
    rows = []
    for index, context in enumerate(contexts, 1):
        candidates = candidates_of(context)
        oracle_action, oracle_reward = oracle_choice(context, cost_weight)
        began = time.perf_counter()
        scored = score_candidates(model, tokenizer, context["state"], candidates)
        score_seconds = time.perf_counter() - began
        by_id = {row["script_id"]: row["score"] for row in scored}
        row = {
            "context_id": context["context_id"], "scenario_id": context["scenario_id"],
            "state_id": context["state_id"], "family": context["deployment_family"],
            "oracle_action": oracle_action, "oracle_reward": oracle_reward,
            "fresh_strength": context.get("fresh_strength"),
            "actions": [{"script_id": action["action_id"],
                         "score": by_id[action["action_id"]],
                         "reward": reward(context, action, cost_weight)}
                        for action in context["actions"]],
            "stop_score": by_id["STOP"],
            "prompt_tokens": scored[0]["prompt_tokens"],
            "score_seconds": round(score_seconds, 3),
        }
        if generation:
            began = time.perf_counter()
            action, status = generate_action(model, tokenizer, context["state"], candidates)
            row["generated_action"] = action
            row["generated_status"] = status
            row["generate_seconds"] = round(time.perf_counter() - began, 3)
        rows.append(row)
        if index % 10 == 0:
            print(f"[suggest] {index}/{len(contexts)}", flush=True)
    return rows


def predict(row, temperature):
    ids = [action["script_id"] for action in row["actions"]] + ["STOP"]
    scores = [action["score"] for action in row["actions"]] + [row["stop_score"]]
    probabilities = softmax(scores, temperature)
    index = max(range(len(probabilities)), key=probabilities.__getitem__)
    return ids[index], probabilities[index], probabilities


def evaluate(rows, temperature, k=5):
    nll = brier = correct = 0.0
    bins = {}
    regrets, rewards = [], []
    reciprocal = 0.0
    for row in rows:
        ids = [action["script_id"] for action in row["actions"]] + ["STOP"]
        label = ids.index(row["oracle_action"])
        predicted, confidence, probabilities = predict(row, temperature)
        correct += int(predicted == row["oracle_action"])
        nll -= math.log(max(probabilities[label], 1e-12))
        brier += sum((p - int(i == label)) ** 2 for i, p in enumerate(probabilities))
        bucket = min(9, int(confidence * 10))
        bins.setdefault(bucket, []).append((confidence, int(predicted == row["oracle_action"])))
        value = 0.0 if predicted == "STOP" else next(
            action["reward"] for action in row["actions"]
            if action["script_id"] == predicted)
        rewards.append(value)
        regrets.append(row["oracle_reward"] - value)
        ranked = sorted(range(len(probabilities)), key=probabilities.__getitem__, reverse=True)
        reciprocal += 1.0 / (ranked.index(label) + 1)
    ndcgs = []
    for row in rows:
        ids = [action["script_id"] for action in row["actions"]] + ["STOP"]
        _, _, probabilities = predict(row, temperature)
        if row["oracle_action"] == "STOP":
            graded = [0.0] * len(row["actions"]) + [1.0]
        else:
            graded = [max(0.0, action["reward"]) for action in row["actions"]] + [0.0]
        order = sorted(range(len(ids)), key=probabilities.__getitem__, reverse=True)[:k]
        ideal = sorted(graded, reverse=True)[:k]
        # Linear gain: exponential gain on rewards <=1 compresses every order to ~1.0
        dcg = sum(graded[i] / math.log2(rank + 2) for rank, i in enumerate(order))
        idcg = sum(value / math.log2(rank + 2) for rank, value in enumerate(ideal))
        if idcg:
            ndcgs.append(dcg / idcg)
    count = len(rows)
    ece = sum(len(group) / count * abs(
        sum(p for p, _ in group) / len(group) - sum(hit for _, hit in group) / len(group))
        for group in bins.values())
    return {
        "contexts": count,
        "top1_agreement": round(correct / count, 4),
        "top1_agreement_ci95": cluster_bootstrap(
            rows, lambda row: float(predict(row, temperature)[0] == row["oracle_action"])),
        "mrr": round(reciprocal / count, 4),
        "ndcg_at_5": round(sum(ndcgs) / len(ndcgs), 4) if ndcgs else None,
        "ndcg_contexts": len(ndcgs),
        "nll": round(nll / count, 4),
        "brier": round(brier / count, 4),
        "ece": round(ece, 4),
        "stop_rate": round(sum(predict(row, temperature)[0] == "STOP" for row in rows) / count, 4),
        "mean_reward": round(sum(rewards) / count, 6),
        "mean_regret": round(sum(regrets) / count, 6),
        "mean_regret_ci95": cluster_bootstrap(rows, lambda row: row["oracle_reward"] - (
            0.0 if predict(row, temperature)[0] == "STOP" else next(
                action["reward"] for action in row["actions"]
                if action["script_id"] == predict(row, temperature)[0]))),
        "median_score_seconds": round(statistics.median([row["score_seconds"] for row in rows]), 3),
        "max_prompt_tokens": max(row["prompt_tokens"] for row in rows),
        "temperature": temperature,
    }


def by_family(rows, temperature):
    families = sorted({row["family"] for row in rows})
    return {family: evaluate([row for row in rows if row["family"] == family], temperature)
            for family in families}


def generation_agreement(rows):
    generated = [row for row in rows if row.get("generated_status") == "ok"]
    if not generated:
        return None
    return {
        "contexts": len(generated),
        "invalid": sum(row.get("generated_status") != "ok" for row in rows),
        "generation_vs_oracle": round(
            sum(row["generated_action"] == row["oracle_action"] for row in generated)
            / len(generated), 4),
        "sequence_vs_generation": round(
            sum(predict(row, 1.0)[0] == row["generated_action"] for row in generated)
            / len(generated), 4),
        "median_generate_seconds": round(
            statistics.median([row["generate_seconds"] for row in generated]), 3),
    }


def markdown(summary, family_rows):
    def fmt(value):
        return "n/a" if value is None else f"{value:.3f}"

    lines = ["# Suggestions Phronesis", "",
             "Toutes les valeurs sont **in-sample** : `ship/hf` a été distillé sur tous les",
             "splits RLVR. Ce n'est pas une calibration validée.", "",
             "| Méthode | Temp | Top-1 | NDCG@5 | NLL | Brier | ECE | STOP | Regret |",
             "|---|---|---|---|---|---|---|---|---|"]
    for label, metrics in summary.items():
        lines.append(
            f"| {label} | {metrics['temperature']} | {fmt(metrics['top1_agreement'])} | "
            f"{fmt(metrics['ndcg_at_5'])} | {fmt(metrics['nll'])} | {fmt(metrics['brier'])} | "
            f"{fmt(metrics['ece'])} | {fmt(metrics['stop_rate'])} | "
            f"{metrics['mean_regret']:.6f} |")
    lines += ["", "| Famille | Contextes | Top-1 | NDCG@5 | ECE |", "|---|---|---|---|---|"]
    for family, metrics in family_rows.items():
        lines.append(f"| {family} | {metrics['contexts']} | {fmt(metrics['top1_agreement'])} | "
                     f"{fmt(metrics['ndcg_at_5'])} | {fmt(metrics['ece'])} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Classement suggest Phronesis")
    parser.add_argument("--split-dir", default=str(ROOT / "data" / "rlvr-full" / "prepared"))
    parser.add_argument("--split", default=None, choices=("train", "validation", "test"))
    parser.add_argument("--contexts", help="JSONL de contextes, au lieu de --split-dir/--split")
    parser.add_argument("--rows", help="rows JSONL déjà collectées; aucun modèle chargé")
    parser.add_argument("--model-dir", default=str(ROOT / "ship" / "hf"))
    parser.add_argument("--device", default=None)
    parser.add_argument("--limit", type=int, default=0, help="0 = tous les contextes")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--cost-weight", type=float, default=0.05)
    parser.add_argument("--generation", action="store_true",
                        help="mesure aussi l'accord avec choose_action (lent)")
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--tag", default="suggestions")
    parser.add_argument("--output-dir", default=str(ROOT / "reports"))
    args = parser.parse_args(argv)

    split = args.split or (Path(args.rows).stem if args.rows else "test")
    if args.rows:
        rows = [json.loads(line) for line in
                Path(args.rows).read_text(encoding="utf-8").splitlines() if line.strip()]
        device = "none (rows replayed)"
        began = time.perf_counter()
        origin = {"source": report_path(args.rows), "in_sample": None,
                  "warning": "rows replayed from disk; no model was loaded"}
    else:
        if args.contexts:
            contexts = [json.loads(line) for line in
                        Path(args.contexts).read_text(encoding="utf-8").splitlines() if line.strip()]
        else:
            contexts = contexts_from(args.split_dir, split)
        if args.limit:
            random.Random(args.seed).shuffle(contexts)
            contexts = contexts[:args.limit]
        import torch
        device = args.device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        model, tokenizer = load_model(args.model_dir, device)
        began = time.perf_counter()
        rows = collect_rows(model, tokenizer, contexts, args.cost_weight, args.generation)
        origin = {"source": report_path(args.contexts) if args.contexts
                  else f"{report_path(args.split_dir)}:{split}",
                  "in_sample": not args.contexts,
                  "warning": ("fresh contexts supplied; verify their non-overlap proof separately."
                              if args.contexts else
                              "ship/hf was distilled on rlvr-full2, which contains these rows; "
                              "numbers are in-distribution.")}
    calibration = load_calibration()
    configured = args.temperature if args.temperature is not None else calibration["temperature"]
    grid = {temperature: evaluate(rows, temperature) for temperature in TEMPERATURES}
    best = min(grid, key=lambda temperature: grid[temperature]["nll"])
    chosen = evaluate(rows, configured)
    report = {
        "schema": "phronesis-suggest-benchmark-v1",
        "split": split, "model_dir": report_path(args.model_dir), "device": device,
        **origin,
        "replayed": bool(args.rows),
        "seconds": round(time.perf_counter() - began, 3),
        "configured_temperature": configured,
        "best_nll_temperature": best,
        "chosen": chosen,
        "generation": generation_agreement(rows),
        "families": by_family(rows, configured),
        "grid": grid,
    }
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    prefix = output / f"{args.tag}-{split}"
    prefix.with_suffix(".json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    prefix.with_suffix(".rows.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    prefix.with_suffix(".md").write_text(
        markdown({"choisi": chosen, f"meilleur NLL": grid[best]}, report["families"]),
        encoding="utf-8")
    with prefix.with_suffix(".csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(chosen))
        writer.writeheader()
        writer.writerows(list(grid.values()) + [chosen])
    print(json.dumps({"split": split, "contexts": len(rows),
                      "top1": chosen["top1_agreement"], "nll": chosen["nll"],
                      "ece": chosen["ece"], "best_temperature": best,
                      "generation": report["generation"], "seconds": report["seconds"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
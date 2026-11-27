"""Fit the sequence-softmax temperature and write nseft/calibration.json.

Default scope is in-sample: ship/hf was distilled on every RLVR split. The
temperature stabilizes the display; it does not turn scores into validated
probabilities. `calibrated: true` requires --fresh --allow-calibrated and rows
built from a context set proven disjoint from data/distill.jsonl.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.scoring import CALIBRATION, load_calibration  # noqa: E402
from scripts.benchmark_suggestions import TEMPERATURES, evaluate  # noqa: E402
from scripts.build_fresh_contexts import candidates_for, distill_inputs, identity  # noqa: E402

LIMITATIONS = [
    "Scores are conditional on the supplied candidate list and are ranking scores, not validated probabilities.",
    "The shipped model was distilled from rlvr-full2, so its validation and test rows are in-sample. The rlvr-53/real/synth contexts are not in that corpus.",
]


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fresh_overlap(rows, distill, contexts=None):
    """Number of rows whose exact model input appears in the distillation corpus.

    Rows written by benchmark_suggestions.py have no state, so they are matched to
    the source contexts by context_id.
    """
    keys = distill_inputs(distill)[0]
    by_id = {context["context_id"]: context for context in contexts or []}
    covered = [row if "state" in row else by_id[row["context_id"]] for row in rows]
    return sum(identity(row["state"], candidates_for(row)) in keys for row in covered)


def split_fresh(rows):
    """Deterministic 70/30 split by scenario, so rows from one deployment stay together."""
    groups = {}
    for row in rows:
        groups.setdefault(row["scenario_id"], []).append(row)
    ordered = sorted(groups, key=lambda name: hashlib.sha256(name.encode()).hexdigest())
    cut = max(1, round(len(ordered) * 0.7))
    fit_rows = [row for name in ordered[:cut] for row in groups[name]]
    eval_rows = [row for name in ordered[cut:] for row in groups[name]]
    return fit_rows, eval_rows


def fit(rows, fresh=False, allow_calibrated=False, overlap=None, basis=None):
    if not rows:
        raise ValueError("empty rows")
    fit_rows, eval_rows = rows, []
    if fresh and allow_calibrated:
        fit_rows, eval_rows = split_fresh(rows)
    eval_scenarios = len({row["scenario_id"] for row in eval_rows})
    grid = {temperature: evaluate(fit_rows, temperature) for temperature in TEMPERATURES}
    best = min(grid, key=lambda temperature: grid[temperature]["nll"])
    holdout = evaluate(eval_rows, best) if eval_rows else None
    calibrated = bool(fresh and allow_calibrated and overlap == 0
                      and eval_scenarios >= 7)
    return {
        "schema": 1, "method": "sequence", "temperature": best,
        "calibrated": calibrated,
        "calibration_scope": "fresh_contexts" if calibrated else "in_sample",
        "target_format": "json_space+eos",
        "fresh_overlap": overlap,
        "eval_scenarios": eval_scenarios,
        "fit": {"contexts": len(fit_rows), "split_basis": basis or ("fresh" if fresh else "unknown"),
                "nll": grid[best]["nll"], "top1_agreement": grid[best]["top1_agreement"],
                "ece": grid[best]["ece"], "grid": grid},
        "holdout": holdout,
        "limitations": LIMITATIONS + ([
            "Temperature was fitted on fresh labelled scenarios and evaluated once on held-out fresh scenarios; keep the model, prompt, target format and catalog hashes tied to this fit."
        ] if calibrated else [
            "No fresh labelled context set with enough held-out scenarios exists yet; calibrated stays false.",
        ]),
    }


def markdown(result):
    grid = result["fit"]["grid"]
    lines = ["# Calibration des probabilités", "",
             f"Température retenue : **{result['temperature']}**.",
             f"Portée : `{result['calibration_scope']}`. Calibré : `{result['calibrated']}`.", "",
             "| Temp | NLL | Top-1 | ECE |", "|---|---|---|---|"]
    for temperature, metrics in grid.items():
        lines.append(f"| {temperature} | {metrics['nll']:.4f} | "
                     f"{metrics['top1_agreement']:.3f} | {metrics['ece']:.4f} |")
    holdout = result.get("holdout")
    if holdout:
        lines += ["", f"Validation indépendante : {holdout['contexts']} contextes, "
                      f"NLL {holdout['nll']:.4f}, top-1 {holdout['top1_agreement']:.3f}, "
                      f"ECE {holdout['ece']:.4f}."]
    lines += ["", *[f"- {item}" for item in result["limitations"]]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Calibration de la softmax de séquence")
    parser.add_argument("--rows", default=str(ROOT / "reports" / "suggestions-validation.rows.jsonl"))
    parser.add_argument("--output", default=str(CALIBRATION))
    parser.add_argument("--report", default=str(ROOT / "reports" / "calibration.md"))
    parser.add_argument("--fresh", action="store_true",
                        help="les rows viennent d'un jeu prouvé hors distillation")
    parser.add_argument("--allow-calibrated", action="store_true",
                        help="autorise calibrated=true avec --fresh uniquement")
    parser.add_argument("--contexts", default=str(ROOT / "data" / "fresh-contexts.jsonl"),
                        help="contextes source pour la preuve de non-recouvrement")
    parser.add_argument("--distill", default=str(ROOT / "data" / "distill.jsonl"),
                        help="corpus de distillation pour la preuve de non-recouvrement")
    parser.add_argument("--exclude-near", action="store_true",
                        help="retire les contextes 'near' du jeu frais (même état après masquage)")
    parser.add_argument("--force", action="store_true",
                        help="remplace un calibration.json déjà calibré")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in Path(args.rows).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    if args.exclude_near:
        rows = [row for row in rows if row.get("fresh_strength") != "near"]
    contexts = []
    if args.fresh and rows and "state" not in rows[0]:
        path = Path(args.contexts)
        contexts = ([json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
                     if line.strip()] if path.exists() else [])
    overlap = fresh_overlap(rows, args.distill, contexts) if args.fresh else None
    if args.fresh and overlap:
        print(f"[WRN] {overlap} ligne(s) en recouvrement avec distill; calibrated reste false",
              file=sys.stderr)
    try:
        result = fit(rows, args.fresh, args.allow_calibrated, overlap, Path(args.rows).stem)
    except ValueError as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 1
    result["rows"] = str(args.rows)
    result["rows_sha256"] = sha256(args.rows)
    previous = load_calibration()
    if previous["calibrated"] and not result["calibrated"] and not args.force:
        print("[ERR] calibration.json est déjà calibré; utiliser --force pour le remplacer",
              file=sys.stderr)
        return 1
    result["previous"] = previous
    print(json.dumps({"temperature": result["temperature"], "calibrated": result["calibrated"],
                      "scope": result["calibration_scope"], "contexts": len(rows),
                      "fresh_overlap": overlap, "eval_scenarios": result["eval_scenarios"],
                      "nll": result["fit"]["nll"], "ece": result["fit"]["ece"]}, indent=2))
    if args.dry_run:
        return 0
    Path(args.output).write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(markdown(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""Compare sequence top-1 with generated top-1 on the same prompts.

Reads the rows written by scripts/benchmark_suggestions.py --generation.
No model is loaded. Gate: below 95% agreement, `choose_action` keeps the
default one-action path and sequence scoring stays confined to `suggest`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nseft.scoring import load_calibration, report_path  # noqa: E402
from scripts.benchmark_phronesis import cluster_bootstrap  # noqa: E402
from scripts.benchmark_suggestions import predict  # noqa: E402

GATE = 0.95


def summarize(rows, temperature):
    valid = [row for row in rows if row.get("generated_status") == "ok"]
    invalid = len(rows) - len(valid)
    # An invalid generation is a disagreement, never a free pass for the gate.
    agreements = [predict(row, temperature)[0] == row["generated_action"] for row in valid]
    agreement_rate = sum(agreements) / len(rows) if rows else None
    valid_rate = len(valid) / len(rows) if rows else 0.0
    sequence_oracle = [predict(row, temperature)[0] == row["oracle_action"] for row in rows]
    generation_oracle = [row["generated_action"] == row["oracle_action"] for row in valid]
    disagreements = [
        {"context_id": row["context_id"], "family": row["family"],
         "sequence": predict(row, temperature)[0], "generation": row["generated_action"],
         "oracle": row["oracle_action"]}
        for row in valid if predict(row, temperature)[0] != row["generated_action"]]
    return {
        "contexts": len(rows), "valid_generations": len(valid), "invalid_generations": invalid,
        "valid_rate": round(valid_rate, 4),
        "top1_agreement": round(agreement_rate, 4) if agreement_rate is not None else None,
        "top1_agreement_valid_only": round(sum(agreements) / len(valid), 4) if valid else None,
        "top1_agreement_ci95": cluster_bootstrap(
            rows, lambda row: float(
                row.get("generated_status") == "ok"
                and predict(row, temperature)[0] == row["generated_action"])),
        "sequence_vs_oracle": round(sum(sequence_oracle) / len(rows), 4) if rows else None,
        "generation_vs_oracle": round(sum(generation_oracle) / len(valid), 4) if valid else None,
        "gate": GATE,
        "gate_passed": bool(agreement_rate is not None and agreement_rate >= GATE
                            and valid_rate >= 0.99),
        "disagreements": disagreements[:20],
        "disagreement_count": len(disagreements),
        "temperature": temperature,
    }


def markdown(report):
    def fmt(value):
        return "n/a" if value is None else f"{value:.3f}"

    lines = ["# Accord top-1 séquence / génération", "",
             f"Contextes : {report['contexts']}. Température : {report['temperature']}.", "",
             "| Mesure | Valeur |", "|---|---|",
             f"| Accord top-1 (invalides = désaccord) | {fmt(report['top1_agreement'])} |",
             f"| Accord top-1 (valides seulement) | {fmt(report['top1_agreement_valid_only'])} |",
             f"| Taux de sorties valides | {fmt(report['valid_rate'])} |",
             f"| IC95 | {report['top1_agreement_ci95']} |",
             f"| Séquence vs oracle | {fmt(report['sequence_vs_oracle'])} |",
             f"| Génération vs oracle | {fmt(report['generation_vs_oracle'])} |",
             f"| Sorties invalides | {report['invalid_generations']} |",
             f"| Gate ≥ {report['gate']:.2f} | {'passe' if report['gate_passed'] else 'échoue'} |",
             "", "Les sorties générées sont in-sample : le modèle a vu le corpus rlvr-full2, source de ces contextes.",
             "Le gate porte sur la cohérence des deux méthodes, pas sur la qualité hors distribution."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Accord top-1 séquence/génération")
    parser.add_argument("--rows", default=str(ROOT / "reports" / "suggestions-test.rows.jsonl"))
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--output", default=str(ROOT / "reports" / "suggest-agreement.json"))
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in Path(args.rows).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    if not rows or "generated_action" not in rows[0]:
        print("[ERR] rows sans génération : relancer benchmark_suggestions.py --generation",
              file=sys.stderr)
        return 1
    temperature = args.temperature if args.temperature is not None else load_calibration()["temperature"]
    report = summarize(rows, temperature)
    report["schema"] = "phronesis-agreement-v1"
    report["rows"] = report_path(args.rows)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    output.with_suffix(".md").write_text(markdown(report), encoding="utf-8")
    print(json.dumps({key: report[key] for key in
                      ("contexts", "top1_agreement", "top1_agreement_ci95", "gate_passed",
                       "invalid_generations")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
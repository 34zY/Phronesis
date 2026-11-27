import json

import pytest

from scripts.benchmark_suggestions import evaluate, predict
from scripts.calibrate_probabilities import fit
from scripts.measure_agreement import summarize


def row(action="a", generated="a", oracle="a"):
    return {
        "context_id": "c1", "scenario_id": "s1", "state_id": "start", "family": "lab",
        "oracle_action": oracle, "oracle_reward": 1.0, "stop_score": -10.0,
        "generated_action": generated, "generated_status": "ok",
        "score_seconds": 1.0, "prompt_tokens": 100,
        "actions": [{"script_id": "a", "score": 0.0, "reward": 1.0},
                    {"script_id": "b", "score": -1.0, "reward": 0.0}],
    }


def test_predict_prefers_highest_score():
    assert predict(row(), 1.0)[0] == "a"
    assert predict(row(), 1.0)[2][0] > predict(row(), 1.0)[2][1]


def test_evaluate_rewards_the_oracle_choice():
    metrics = evaluate([row()], 1.0)
    assert metrics["top1_agreement"] == 1.0
    assert metrics["mean_regret"] == 0.0
    assert metrics["ndcg_at_5"] == 1.0
    assert metrics["ndcg_contexts"] == 1
    assert 0.0 <= metrics["ece"] <= 1.0


def test_evaluate_matches_a_hand_computed_reference():
    import math
    metrics = evaluate([row()], 1.0)
    probabilities = predict(row(), 1.0)[2]
    assert metrics["nll"] == pytest.approx(-math.log(probabilities[0]), abs=1e-4)
    assert metrics["brier"] == pytest.approx(
        sum((p - int(index == 0)) ** 2 for index, p in enumerate(probabilities)), abs=1e-4)
    assert metrics["ece"] == pytest.approx(abs(probabilities[0] - 1.0), abs=1e-4)
    assert metrics["mrr"] == 1.0


def test_ndcg_rewards_a_correct_stop():
    item = row(generated="STOP", oracle="STOP")
    item["actions"] = [{"script_id": "a", "score": 0.0, "reward": 0.0}]
    item["stop_score"] = 10.0
    metrics = evaluate([item], 1.0)
    assert metrics["ndcg_contexts"] == 1
    assert metrics["top1_agreement"] == 1.0


def test_agreement_gate_passes_and_fails():
    passed = summarize([row()], 1.0)
    assert passed["gate_passed"] is True and passed["top1_agreement"] == 1.0
    failed = summarize([row(generated="b")], 1.0)
    assert failed["gate_passed"] is False
    assert failed["disagreement_count"] == 1


def test_agreement_counts_invalid_generations_as_disagreement():
    invalid = row()
    invalid["generated_status"] = "invalid"
    report = summarize([invalid], 1.0)
    assert report["top1_agreement"] == 0.0
    assert report["top1_agreement_valid_only"] is None
    assert report["valid_rate"] == 0.0
    assert report["gate_passed"] is False
    assert report["invalid_generations"] == 1


def test_agreement_gate_rejects_a_low_valid_rate():
    invalid = row()
    invalid["generated_status"] = "invalid"
    report = summarize([row(), invalid], 1.0)
    assert report["top1_agreement"] == 0.5
    assert report["top1_agreement_valid_only"] == 1.0
    assert report["gate_passed"] is False


def test_calibration_stays_uncalibrated_by_default():
    result = fit([row(), row(generated="b")])
    assert result["calibrated"] is False
    assert result["calibration_scope"] == "in_sample"
    assert result["temperature"] in result["fit"]["grid"]


def test_calibration_requires_fresh_and_allow():
    assert fit([row()], fresh=True)["calibrated"] is False
    assert fit([row()], allow_calibrated=True)["calibrated"] is False
    assert fit([row()], fresh=True, allow_calibrated=True)["calibrated"] is False


def many_rows(scenarios=30, per=4):
    rows = []
    for scenario in range(scenarios):
        for index in range(per):
            item = row()
            item["scenario_id"] = f"s{scenario}"
            item["context_id"] = f"c{scenario}-{index}"
            rows.append(item)
    return rows


def test_fresh_calibration_needs_a_real_holdout():
    result = fit(many_rows(), fresh=True, allow_calibrated=True, overlap=0)
    assert result["calibrated"] is True
    assert result["calibration_scope"] == "fresh_contexts"
    assert result["holdout"]["contexts"] >= 20
    assert result["eval_scenarios"] >= 7


def test_fresh_overlap_matches_rows_without_state(tmp_path):
    from nseft.grpo import prompt_for
    from scripts.build_fresh_contexts import candidates_for
    from scripts.calibrate_probabilities import fresh_overlap

    state = {"host": "10.0.0.1", "port": 80, "service": "http", "known_findings": ["port 80/tcp open"]}
    context = {"context_id": "c1", "state": state,
               "actions": [{"action_id": "http-title",
                            "candidate": {"script_id": "http-title", "description": "title"}}]}
    distill = tmp_path / "distill.jsonl"
    distill.write_text(json.dumps({"prompt": prompt_for(state, candidates_for(context))}) + "\n",
                       encoding="utf-8")
    rows = [{"context_id": "c1", "actions": [{"script_id": "http-title"}]}]
    assert fresh_overlap(rows, distill, [context]) == 1
    other = {**context, "state": {**state, "port": 443}}
    assert fresh_overlap(rows, distill, [other]) == 0


def test_fresh_calibration_rejects_overlap():
    result = fit(many_rows(), fresh=True, allow_calibrated=True, overlap=1)
    assert result["calibrated"] is False
    assert result["fresh_overlap"] == 1


def test_calibration_rejects_empty_rows():
    with pytest.raises(ValueError):
        fit([])


def test_rows_are_json_serializable():
    metrics = evaluate([row()], 1.0)
    json.dumps(metrics)
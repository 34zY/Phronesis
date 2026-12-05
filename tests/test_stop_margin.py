import math

from nseft import scoring


def fake_scores(stop_score):
    def score(model, tokenizer, state, candidates, temperature=1.0):
        rows = [{"script_id": "redis-info", "score": -2.0}, {"script_id": "banner", "score": -3.0},
                {"script_id": "STOP", "score": stop_score}]
        for row, p in zip(rows, scoring.softmax([r["score"] for r in rows], temperature)):
            row["probability"] = p
        return rows
    return score


def test_margin_turns_a_narrow_stop_into_a_script(monkeypatch):
    monkeypatch.setattr(scoring, "score_candidates", fake_scores(-1.7))  # STOP ahead by 0.3 < STOP_MARGIN
    assert scoring.rank_candidates(None, None, {}, [], stop_margin=0)[0]["script_id"] == "STOP"
    ranked = scoring.rank_candidates(None, None, {}, [])
    assert ranked[0]["script_id"] == "redis-info"
    assert math.isclose(sum(r["probability"] for r in ranked), 1.0)


def test_clear_stop_survives_the_margin(monkeypatch):
    monkeypatch.setattr(scoring, "score_candidates", fake_scores(0.0))  # STOP ahead by 2.0 > STOP_MARGIN
    assert scoring.rank_candidates(None, None, {}, [])[0]["script_id"] == "STOP"

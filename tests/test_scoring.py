import math

import json

import pytest

from nseft.scoring import candidate_target, in_training_range, load_calibration, messages_for, softmax


def test_training_target_uses_space_and_json():
    assert candidate_target("http-title") == '{"action": "http-title"}'


def test_softmax_is_normalized_and_includes_stop_values():
    values = softmax([0.0, -1.0, -2.0], temperature=1.0)
    assert abs(sum(values) - 1.0) < 1e-9
    assert all(value >= 0 for value in values)
    assert values[0] > values[1] > values[2]


def test_messages_use_the_same_candidate_shape_as_generation():
    state = {"host": "h", "port": 80, "service": "http"}
    content = json.loads(messages_for(state, [
        {"script_id": "http-title", "description": "title", "categories": ["safe"]}])[1]["content"])
    assert content["candidates"] == [{"id": "http-title", "description": "title"}]
    assert content["stop"] == "STOP"


def test_calibration_is_explicitly_uncalibrated_by_default():
    calibration = load_calibration()
    assert calibration["calibrated"] is False
    assert calibration["calibration_scope"] in ("none", "in_sample", "fresh_contexts")
    assert math.isfinite(calibration["temperature"])


def test_calibration_rejects_a_nonpositive_temperature(tmp_path):
    path = tmp_path / "calibration.json"
    path.write_text('{"temperature": 0}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_calibration(path)

def test_training_range_flags_wide_or_long_prompts():
    assert in_training_range(14, 1572)
    assert not in_training_range(15, 400)
    assert not in_training_range(3, 1573)

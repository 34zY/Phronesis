import pytest

from nseft.phronesis import UnlistedAction, parse_action


@pytest.fixture
def candidates():
    return [
        {"script_id": "ssl-cert", "description": "Read certificate"},
        {"script_id": "http-title", "description": "Read page title"},
    ]


@pytest.mark.parametrize("answer,expected", [
    ('{"action":"ssl-cert"}', "ssl-cert"),
    ('{"action":"STOP"}', "STOP"),
])
def test_phronesis_accepts_candidate_or_stop(answer, expected, candidates):
    assert parse_action(answer, candidates) == expected


@pytest.mark.parametrize("answer", [
    "not json",
    '{"action":"/tmp/other.nse"}',
    '{"action":3}',
    '[]',
])
def test_phronesis_rejects_invalid_or_unlisted_actions(answer, candidates):
    with pytest.raises(ValueError):
        parse_action(answer, candidates)


def test_unlisted_action_is_distinguishable_from_malformed_output(candidates):
    with pytest.raises(UnlistedAction):
        parse_action('{"action":"http-server"}', candidates)
    with pytest.raises(ValueError) as malformed:
        parse_action("not json", candidates)
    assert not isinstance(malformed.value, UnlistedAction)

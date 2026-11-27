import io

import pytest

import nmap_select
from nmap_select import host_states, pick_candidates, valid_script_id, valid_target


@pytest.mark.parametrize("target", ["192.0.2.1", "192.0.2.0/24", "2001:db8::1", "scan.example", "10.0.0.1-10"])
def test_valid_target_accepts_nmap_host_forms(target):
    assert valid_target(target)


@pytest.mark.parametrize("target", ["-oX", "host;whoami", "host name", "", "-Pn"])
def test_valid_target_rejects_option_injection(target):
    assert not valid_target(target)


@pytest.mark.parametrize("script_id", ["http-title", "ssl-cert", "custom_1"])
def test_valid_script_id(script_id):
    assert valid_script_id(script_id)


@pytest.mark.parametrize("script_id", ["../evil", "-oX", "path/script", ".."])
def test_invalid_script_id(script_id):
    assert not valid_script_id(script_id)


def test_host_states_rejects_entity_declarations():
    with pytest.raises(ValueError, match="entités"):
        host_states(io.BytesIO(b'<!DOCTYPE foo [<!ENTITY x "abc">]><nmaprun/>'))


def test_manual_candidates_keep_user_order(tmp_path, monkeypatch):
    for name in ("first", "second"):
        (tmp_path / f"{name}.nse").write_text("description = [[Lab script]]", encoding="utf-8")
    monkeypatch.setattr(nmap_select, "PERSONAL_DIR", tmp_path)

    result = pick_candidates("https", 443, set(), [], "second,first,second", 8)

    assert [candidate["script_id"] for candidate in result] == ["second", "first"]

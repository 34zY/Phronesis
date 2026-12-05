import io
import json

import pytest

import nmap_select
from nseft.output import Logger, result_json, result_line, shell_command, table


class FakeStdin:
    def __init__(self, data=b"", tty=False):
        self.buffer = io.BytesIO(data)
        self._tty = tty

    def isatty(self):
        return self._tty


def test_no_argument_tty_prints_help(monkeypatch, capsys):
    monkeypatch.setattr(nmap_select.sys, "stdin", FakeStdin(tty=True))
    assert nmap_select.main([]) == 0
    assert "usage: phronesis" in capsys.readouterr().out


def test_empty_pipe_is_a_usage_error(monkeypatch, capsys):
    monkeypatch.setattr(nmap_select.sys, "stdin", FakeStdin(data=b"", tty=False))
    assert nmap_select.main([]) == 2
    assert "stdin vide" in capsys.readouterr().err


def test_catalog_does_not_need_the_model(capsys):
    assert nmap_select.main(["--catalog"]) == 0
    out = capsys.readouterr().out
    assert "http-title" in out
    assert "CVE-2021-21972" in out


def test_catalog_jsonl_is_valid_json(capsys):
    assert nmap_select.main(["--catalog", "-json"]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    assert json.loads(first)["script_id"]


def test_pick_candidates_excludes_risky_by_default():
    catalog, _ = nmap_select.load_catalog()
    rows = nmap_select.pick_candidates("http", 80, set(), catalog, "", 8, False)
    assert rows
    assert all("intrusive" not in row["categories"] for row in rows)
    assert all("external" not in row["categories"] for row in rows)
    assert all(row["source"] == "nmap-official" for row in rows)


def test_pick_candidates_allows_risk_with_flag():
    catalog, _ = nmap_select.load_catalog()
    safe = nmap_select.pick_candidates("http", 80, set(), catalog, "", 50, False)
    broader = nmap_select.pick_candidates("http", 80, set(), catalog, "", 50, True)
    assert all("intrusive" not in row["categories"] for row in safe)
    assert any("intrusive" in row["categories"] for row in broader)


def test_pick_candidates_all_scripts_adds_community_but_not_external():
    catalog, _ = nmap_select.load_catalog()
    official = nmap_select.pick_candidates("http", 80, set(), catalog, "", 50, False, False)
    broad = nmap_select.pick_candidates("http", 80, set(), catalog, "", 200, False, True)
    assert all(row["source"] == "nmap-official" for row in official)
    assert any(row["source"] != "nmap-official" for row in broad)
    assert all("external" not in row["categories"] for row in broad)


def test_shell_command_quotes_spaces():
    command = shell_command(["wsl", "nmap", "--script", "http-title", "host name"])
    assert "'host name'" in command


def test_result_line_and_json():
    assert "host:443/tcp" in result_line("host", 443, "https", "ssl-cert", no_color=True)
    record = {"host": "host", "port": 443, "decision": "STOP"}
    assert json.loads(result_json(record))["decision"] == "STOP"


def test_table_has_headers(capsys):
    table([{"host": "h", "port": 443, "service": "https", "decision": "ssl-cert", "summary": "cert"}],
          no_color=True)
    out = capsys.readouterr().out
    assert "HOST" in out and "DECISION" in out and "ssl-cert" in out


def test_logger_silent_hides_info(capsys):
    Logger(silent=True).info("hidden")
    assert capsys.readouterr().err == ""
    Logger(silent=False, no_color=True).warn("visible")
    assert "visible" in capsys.readouterr().err


def test_suggest_catalog_dispatch_without_model(capsys):
    assert nmap_select.main(["suggest", "--catalog"]) == 0
    assert "http-title" in capsys.readouterr().out


def test_update_db_dispatch_does_not_start_nmap(monkeypatch, capsys):
    def fail():
        raise AssertionError("nmap should not be resolved for update-db")
    monkeypatch.setattr(nmap_select, "resolve_nmap", fail)
    assert nmap_select.main(["update-db", "--check"]) == 0
    assert "scripts" in capsys.readouterr().out


def test_profile_applies_to_catalog_output(tmp_path, capsys):
    profile = tmp_path / "profile.yaml"
    profile.write_text("schema: 1\nformat: jsonl\n", encoding="utf-8")
    assert nmap_select.main(["suggest", "--profile", str(profile), "--catalog"]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    assert json.loads(first)["script_id"]


def test_cli_format_overrides_profile(tmp_path, capsys):
    profile = tmp_path / "profile.yaml"
    profile.write_text("schema: 1\nformat: jsonl\n", encoding="utf-8")
    assert nmap_select.main(["suggest", "--profile", str(profile),
                             "--format", "lines", "--catalog"]) == 0
    assert not capsys.readouterr().out.lstrip().startswith("{")


def test_profile_unknown_key_is_a_usage_error(tmp_path):
    profile = tmp_path / "profile.yaml"
    profile.write_text("schema: 1\nbogus: 1\n", encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        nmap_select.main(["suggest", "--profile", str(profile), "--catalog"])
    assert error.value.code == 2


def test_version(capsys):
    assert nmap_select.main(["--version"]) == 0
    assert "phronesis" in capsys.readouterr().out

def test_unlisted_model_action_is_treated_as_stop(monkeypatch, tmp_path, capsys):
    pytest.importorskip("torch")
    import nseft.phronesis as phronesis

    def unlisted(*args):
        raise phronesis.UnlistedAction("outside the candidate list")

    monkeypatch.setattr(phronesis, "load_model", lambda *args: (None, None))
    monkeypatch.setattr(phronesis, "choose_action", unlisted)
    # The unlisted action is never run: the decision goes back to the ranking of the listed candidates.
    monkeypatch.setattr(nmap_select, "rank_candidates",
                        lambda *args: [{"script_id": "STOP", "probability": 0.9}])
    (tmp_path / "model.safetensors").write_bytes(b"")
    xml = tmp_path / "scan.xml"
    xml.write_text(
        '<nmaprun><host><status state="up"/><address addr="192.0.2.10" addrtype="ipv4"/>'
        '<ports><port protocol="tcp" portid="80"><state state="open"/>'
        '<service name="http"/></port></ports></host></nmaprun>',
        encoding="utf-8")
    code = nmap_select.main(["--xml", str(xml), "--model-dir", str(tmp_path),
                             "--format", "lines", "--no-color"])
    captured = capsys.readouterr()
    assert code == 0
    assert "STOP" in captured.out
    assert "traité comme STOP" in captured.err

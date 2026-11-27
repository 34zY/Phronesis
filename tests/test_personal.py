from nseft.library import script_metadata
from nseft.personal import merge_catalogs, personal_rows


def write_script(path, documented=True):
    text = 'categories = {"safe", "discovery"}\n'
    if documented:
        text += 'description = [[Checks a custom HTTP marker.]]\n@output\n-- |_my-check: ok --\n'
    path.write_text(text, encoding="utf-8")


def test_personal_documented_script_is_auto_allowed(tmp_path):
    script = tmp_path / "my-check.nse"
    write_script(script)
    rows = personal_rows(tmp_path)
    assert rows[0]["source"] == "personal"
    assert rows[0]["documented"] is True
    assert rows[0]["auto_allowed"] is True
    assert rows[0]["families"] == ["http"]


def test_personal_undocumented_script_is_not_auto_allowed(tmp_path):
    script = tmp_path / "my-check.nse"
    write_script(script, documented=False)
    rows = personal_rows(tmp_path)
    assert rows[0]["documented"] is False
    assert rows[0]["auto_allowed"] is False


def test_official_duplicate_shadows_personal_by_default(tmp_path):
    script = tmp_path / "http-title.nse"
    write_script(script)
    official = [script_metadata(script, "nmap-official", tmp_path)]
    personal = personal_rows(tmp_path)
    merged, diagnostics = merge_catalogs(official, personal)
    assert len(merged) == 1
    assert merged[0]["source"] == "nmap-official"
    assert diagnostics[0]["reason"] == "duplicate"
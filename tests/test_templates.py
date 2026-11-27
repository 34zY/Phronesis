from nseft.templates import apply_templates, load_templates


def template_file(tmp_path, name, body):
    path = tmp_path / f"{name}.yaml"
    path.write_text(body, encoding="utf-8")
    return path


def test_template_matches_http_and_boosts(tmp_path):
    path = template_file(tmp_path, "http", """
schema: 1
id: http-any-port
when:
  service: [http, https]
apply:
  scripts: ["http-*"]
  add: [http-title]
  exclude: [http-brute]
  logit_boost: 0.7
""")
    templates = load_templates([path])
    catalog = [
        {"script_id": "http-title", "description": "title", "categories": ["safe"]},
        {"script_id": "http-brute", "description": "brute", "categories": ["intrusive"]},
        {"script_id": "ssh-hostkey", "description": "key", "categories": ["safe"]},
    ]
    candidates = [catalog[2]]
    result, boosts, reasons, stop, matched = apply_templates(
        templates, {"port": 80, "service": "http"},
        {"port": 80, "protocol": "tcp", "service": "http", "evidence": []},
        set(), candidates, catalog, lambda row: row["script_id"] == "http-title")
    assert [row["script_id"] for row in result] == ["ssh-hostkey", "http-title"]
    assert boosts["http-title"] == 0.7
    assert reasons["http-title"] == ["http-any-port"]
    assert matched == ["http-any-port"]
    assert stop is False


def test_template_exclude_wins_over_boost(tmp_path):
    path = template_file(tmp_path, "exclude", """
schema: 1
id: exclude
when:
  port: 80
apply:
  scripts: ["http-*"]
  exclude: ["http-*"]
  logit_boost: 2.0
""")
    templates = load_templates([path])
    row = {"script_id": "http-title", "description": "title", "categories": ["safe"]}
    result, boosts, _, _, _ = apply_templates(
        templates, {"port": 80, "service": "http"},
        {"port": 80, "protocol": "tcp", "service": "http", "evidence": []},
        set(), [row], [row], lambda candidate: True)
    assert result == []
    assert boosts == {}


def test_template_rejects_unknown_keys(tmp_path):
    path = template_file(tmp_path, "bad", """
schema: 1
id: bad
when:
  port: 80
apply:
  unknown: true
""")
    try:
        load_templates([path])
    except ValueError as exc:
        assert "apply" in str(exc)
    else:
        raise AssertionError("unknown key accepted")
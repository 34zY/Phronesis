import json

from nseft.profiles import MAX_FILE, load_profile


def profile_file(tmp_path, body, suffix=".yaml"):
    path = tmp_path / f"profile{suffix}"
    path.write_text(body, encoding="utf-8")
    return path


def expect_error(path, needle):
    try:
        load_profile(path)
    except ValueError as exc:
        assert needle in str(exc), str(exc)
    else:
        raise AssertionError(f"profile accepted: {path}")


def test_valid_yaml_profile(tmp_path):
    path = profile_file(tmp_path, """
schema: 1
templates: [templates/wordpress.yaml]
top: 12
max_candidates: 40
top_k: 5
min_prob: 0.1
stop_threshold: 0.75
format: jsonl
method: generative
all_scripts: false
allow_risky: true
allow_external: false
personal_dir: personal
datadir: /usr/share/nmap
model_dir: models/phronesis
device: cpu
""")
    profile = load_profile(path)
    assert profile["templates"] == ["templates/wordpress.yaml"]
    assert profile["top"] == 12
    assert profile["min_prob"] == 0.1
    assert profile["allow_risky"] is True
    assert profile["datadir"] == "/usr/share/nmap"
    assert "schema" not in profile


def test_valid_json_profile(tmp_path):
    path = profile_file(tmp_path, json.dumps({"schema": 1, "top": 4, "format": "table"}), ".json")
    assert load_profile(path) == {"top": 4, "format": "table"}


def test_empty_file_returns_empty_profile(tmp_path):
    assert load_profile(profile_file(tmp_path, "")) == {}
    assert load_profile(profile_file(tmp_path, "  \n\n", ".json")) == {}


def test_non_mapping_rejected(tmp_path):
    expect_error(profile_file(tmp_path, "- top\n"), "mapping")


def test_unknown_key_names_the_key(tmp_path):
    expect_error(profile_file(tmp_path, "top: 8\ncustom_script_shell: id\n"), "custom_script_shell")


def test_bad_type_rejected(tmp_path):
    expect_error(profile_file(tmp_path, "top: eight\n"), "top")
    expect_error(profile_file(tmp_path, "device: \"  \"\n"), "device")
    expect_error(profile_file(tmp_path, "format: xml\n"), "format")


def test_bool_rejected_where_int_expected(tmp_path):
    expect_error(profile_file(tmp_path, "top: true\n"), "top")
    expect_error(profile_file(tmp_path, "min_prob: false\n"), "min_prob")


def test_out_of_range_rejected(tmp_path):
    expect_error(profile_file(tmp_path, "top: 0\n"), "top")
    expect_error(profile_file(tmp_path, "min_prob: 1.5\n"), "min_prob")
    expect_error(profile_file(tmp_path, "stop_threshold: -0.1\n"), "stop_threshold")


def test_nan_and_inf_rejected(tmp_path):
    expect_error(profile_file(tmp_path, "min_prob: .nan\n"), "min_prob")
    expect_error(profile_file(tmp_path, "stop_threshold: .inf\n"), "stop_threshold")


def test_oversized_file_rejected(tmp_path):
    body = "# " + "x" * (MAX_FILE + 10) + "\n"
    expect_error(profile_file(tmp_path, body), "too large")


def test_template_list_limit(tmp_path):
    too_many = "\n".join(f"  - t{i}.yaml" for i in range(101))
    expect_error(profile_file(tmp_path, f"templates:\n{too_many}\n"), "templates")
    ok = "\n".join(f"  - t{i}.yaml" for i in range(100))
    assert len(load_profile(profile_file(tmp_path, f"templates:\n{ok}\n"))["templates"]) == 100


def test_schema_version(tmp_path):
    expect_error(profile_file(tmp_path, "schema: 2\ntop: 8\n"), "schema")
    assert load_profile(profile_file(tmp_path, "schema: 1\ntop: 8\n")) == {"top": 8}

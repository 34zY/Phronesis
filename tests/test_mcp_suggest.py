import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "integrations" / "mcp" / "phronesis_mcp.py"
SCAN = ROOT / "examples" / "quickstart-scan.xml"

PERSONAL_SCRIPTS = {
    "http-internal-admin-panel.nse": """description = [[
Looks for internal administration panels (/admin, /manage, /console) exposed on an
HTTP service and reports the login page when one answers with a 200 or a 401.
]]
""",
    "http-api-version.nse": """description = [[
Reads the version of the web framework behind an HTTP service by requesting
its /api/version endpoint and comparing the answer with a list of known releases.
]]
""",
}
PERSONAL_TAIL = """author = "demo"
license = "Same as Nmap--See https://nmap.org/book/man-legal.html"
categories = {"safe", "discovery"}

portrule = function(host, port)
  return port.protocol == "tcp" and port.state == "open"
end

action = function(host, port)
  return "demo only: no request is sent in this file"
end
"""

EXPECTED = [
    ("http-title", 0.291, "official"),
    ("http-server-header", 0.198, "official"),
    ("http-methods", 0.182, "official"),
    ("http-internal-admin-panel", 0.157, "personal"),
    ("http-robots.txt", 0.066, "official"),
    ("http-aspnet-debug", 0.051, "official"),
]


@pytest.fixture(scope="module")
def server():
    spec = importlib.util.spec_from_file_location("phronesis_mcp", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def personal_root(tmp_path, monkeypatch):
    folder = tmp_path / "my-nse"
    folder.mkdir()
    for name, head in PERSONAL_SCRIPTS.items():
        (folder / name).write_text(head + PERSONAL_TAIL, encoding="utf-8")
    monkeypatch.setenv("PHRONESIS_PERSONAL_ROOT", str(tmp_path))
    return tmp_path


def test_real_cli_ranking(server, personal_root, monkeypatch):
    # The reference probabilities were measured on CPU; GPU kernels drift by ~0.02.
    monkeypatch.setenv("PHRONESIS_DEVICE", "cpu")
    monkeypatch.delenv("PHRONESIS_CLI", raising=False)
    result = server.suggest_scripts(SCAN.read_text(encoding="utf-8"), top_k=6,
                                    personal_dir="my-nse")
    assert len(result["results"]) == 1
    port = result["results"][0]
    ranking = port["ranking"]
    assert [row["script"] for row in ranking] == [row[0] for row in EXPECTED]
    for row, (script, probability, source) in zip(ranking, EXPECTED):
        assert row["probability"] == pytest.approx(probability, abs=0.001), script
        assert row["source"] == source
        assert set(row) == {"script", "probability", "source"}
    assert "--script http-title" in port["command"]


def test_personal_dir_outside_root_is_refused(server, personal_root, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    with pytest.raises(server.ToolError, match="hors de PHRONESIS_PERSONAL_ROOT"):
        server.suggest_scripts(SCAN.read_text(encoding="utf-8"), personal_dir=str(outside))
    with pytest.raises(server.ToolError, match="hors de PHRONESIS_PERSONAL_ROOT"):
        server.suggest_scripts(SCAN.read_text(encoding="utf-8"), personal_dir="../")


def test_personal_dir_refused_without_root(server, monkeypatch, tmp_path):
    monkeypatch.delenv("PHRONESIS_PERSONAL_ROOT", raising=False)
    with pytest.raises(server.ToolError, match="PHRONESIS_PERSONAL_ROOT n'est pas défini"):
        server.suggest_scripts(SCAN.read_text(encoding="utf-8"), personal_dir=str(tmp_path))


def test_oversized_xml_is_refused(server):
    xml = "<nmaprun>" + " " * server.MAX_XML_BYTES + "</nmaprun>"
    with pytest.raises(server.ToolError, match="limite"):
        server.suggest_scripts(xml)


@pytest.mark.parametrize("top_k", [0, 15, True])
def test_top_k_out_of_bounds_is_refused(server, top_k):
    with pytest.raises(server.ToolError, match="top_k"):
        server.suggest_scripts(SCAN.read_text(encoding="utf-8"), top_k=top_k)

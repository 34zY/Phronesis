import json
from pathlib import Path

import pytest

from nseft.library import (
    default_safe, load_catalog, resolve_library, script_metadata, verify_library,
)

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "nse-library"


pytestmark = pytest.mark.skipif(not (LIBRARY / "manifest.json").is_file(),
                                reason="bundled NSE library not built")


def test_library_manifest_and_catalog_are_consistent():
    result = verify_library(LIBRARY)
    assert result["scripts"] >= 619
    rows = load_catalog(LIBRARY / "catalog.jsonl", LIBRARY)
    ids = [row["script_id"] for row in rows]
    assert len(ids) == len(set(ids))
    assert "http-title" in ids
    assert "http-server-header" in ids


def test_default_pool_is_official_safe_only():
    rows = load_catalog(LIBRARY / "catalog.jsonl", LIBRARY)
    by_id = {row["script_id"]: row for row in rows}
    assert by_id["http-title"]["auto_allowed"] is True
    assert by_id["http-server-header"]["auto_allowed"] is True
    assert by_id["http-brute"]["auto_allowed"] is False
    assert by_id["asn-query"]["auto_allowed"] is False
    assert by_id["auth-spoof"]["auto_allowed"] is False
    assert by_id["dns-cname-dangling"]["auto_allowed"] is False  # community


def test_risky_categories_are_not_default_safe():
    assert default_safe(["safe", "discovery"])
    assert default_safe(["version"])
    assert not default_safe(["safe", "intrusive"])
    assert not default_safe(["external"])
    assert not default_safe([])


def test_library_reserves_community_duplicates_out_of_catalog():
    rows = load_catalog(LIBRARY / "catalog.jsonl", LIBRARY)
    ids = {row["script_id"] for row in rows}
    assert "vulners" in ids
    assert "NSE-scripts" not in ids
    assert "exploit-xunlei-rce" in ids
    assert next(row for row in rows if row["script_id"] == "vulners")["auto_allowed"] is False


def test_script_metadata_extracts_model_description(tmp_path):
    script = tmp_path / "demo.nse"
    script.write_text(
        'description = [[Long summary for display.]]\n'
        'categories = {"safe", "discovery"}\n'
        'license = "Same as Nmap--See https://nmap.org/book/man-legal.html"\n'
        'portrule = function() return true end\n'
        'action = function() return "-- |_demo: found --" end\n'
        '@output\n'
        '-- |_demo: found --\n',
        encoding="utf-8",
    )
    row = script_metadata(script, "nmap-official", tmp_path)
    assert row["script_id"] == "demo"
    assert row["description"].startswith("-- |_demo: found")
    assert row["summary"] == "Long summary for display."
    assert row["categories"] == ["safe", "discovery"]
    assert row["default_safe"] is True
    assert row["license"] == "NPSL-0.95"
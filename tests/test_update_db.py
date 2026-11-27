from pathlib import Path

import pytest

from nseft.library import verify_library
from nseft.update_db import check, main

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "nse-library"


pytestmark = pytest.mark.skipif(not (LIBRARY / "manifest.json").is_file(),
                                reason="bundled NSE library not built")


def test_check_is_read_only(capsys):
    assert check(LIBRARY) == 0
    out = capsys.readouterr().out
    assert '"scripts"' in out


def test_update_db_check_dispatch(capsys):
    assert main(["--check", "--library", str(LIBRARY)]) == 0
    assert "nse-library" in capsys.readouterr().out


def test_verify_library_still_valid():
    assert verify_library(LIBRARY)["scripts"] >= 619
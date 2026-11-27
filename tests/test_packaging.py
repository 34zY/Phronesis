import tomllib
from pathlib import Path

import nseft

ROOT = Path(__file__).resolve().parents[1]


def test_console_script_and_version():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["scripts"]["phronesis"] == "nmap_select:main"
    assert data["project"]["version"] == nseft.__version__


def test_selector_module_exists():
    assert (ROOT / "nmap_select.py").is_file()
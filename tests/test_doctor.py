"""phronesis doctor et verification des poids, sans reseau."""
from nseft import doctor, weights


def test_missing_weights_reported_without_download(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(weights.ENV_VAR, str(tmp_path / "empty"))
    monkeypatch.setattr(weights, "ensure_weights",
                        lambda target: (_ for _ in ()).throw(AssertionError("download attempted")))
    doctor.main([])
    line = next(l for l in capsys.readouterr().out.splitlines() if l.startswith(("OK poids", "KO poids")))
    assert line.startswith("KO poids")


def test_corrupted_weights_are_reported(tmp_path, monkeypatch, capsys):
    (tmp_path / weights.WEIGHTS_FILE).write_bytes(b"not the real model")
    monkeypatch.setenv(weights.ENV_VAR, str(tmp_path))
    assert doctor.main([]) == 1
    out = capsys.readouterr().out
    assert "KO poids" in out
    assert weights.WEIGHTS_FILE in out


def test_verify_lists_bad_files(tmp_path):
    (tmp_path / weights.WEIGHTS_FILE).write_bytes(b"x")
    bad = weights.verify_model_dir(tmp_path)
    assert weights.WEIGHTS_FILE in bad
    assert "config.json" in bad


import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def healthy(tmp_path, monkeypatch):
    library = tmp_path / "nse-library"
    (library / "scripts").mkdir(parents=True)
    (library / "nselib").mkdir()
    (library / "scripts" / "demo.nse").write_text("-- demo", encoding="utf-8")
    monkeypatch.setattr(doctor, "resolve_library", lambda: library)
    calls = []

    def resolve(download=True, **kwargs):
        calls.append(download)
        assert download is False
        return tmp_path / "model"

    monkeypatch.setattr(weights, "resolve_model_dir", resolve)
    monkeypatch.setattr(weights, "verify_model_dir", lambda path: [])
    fake_torch = SimpleNamespace(
        __version__="test", cuda=SimpleNamespace(is_available=lambda: False),
        backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: False)))
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setattr(doctor.platform, "system", lambda: "Linux")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    monkeypatch.setenv("PATH", str(bin_dir))
    for suffix in ("", ".exe"):
        path = bin_dir / ("nmap" + suffix)
        path.write_bytes(b"test executable")
        path.chmod(0o755)
    return SimpleNamespace(library=library, torch=fake_torch, calls=calls)


def os_release(monkeypatch, content):
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path.as_posix().endswith("/etc/os-release"):
            return content
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)


def test_doctor_all_ok_without_download(healthy, capsys):
    assert doctor.main([]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 6
    assert all(line.startswith("OK ") for line in lines)
    assert healthy.calls == [False]


@pytest.mark.parametrize(("device", "expected"), [("cpu", "cpu"), ("cuda", "cuda:0"), ("mps", "mps")])
def test_device_detection(healthy, capsys, device, expected):
    healthy.torch.cuda.is_available = lambda: device == "cuda"
    healthy.torch.backends.mps.is_available = lambda: device == "mps"
    assert doctor.main([]) == 0
    assert "OK appareil : " + expected in capsys.readouterr().out


@pytest.mark.parametrize(("system", "release", "command"), [
    ("Windows", "", "winget install --id Insecure.Nmap --exact"),
    ("Darwin", "", "brew install nmap"),
    ("Linux", "ID=debian\n", "sudo apt install nmap"),
    ("Linux", "ID=ubuntu\n", "sudo apt install nmap"),
    ("Linux", "ID=fedora\n", "sudo dnf install nmap"),
    ("Linux", "ID=arch\n", "sudo pacman -S nmap"),
    ("Linux", "ID=opensuse-leap\n", "sudo zypper install nmap"),
    ("Linux", "ID=opensuse-tumbleweed\n", "sudo zypper install nmap"),
    ("Linux", 'ID=derivative\nID_LIKE="suse linux"\n', "sudo zypper install nmap"),
])
def test_missing_nmap_reports_os_command(healthy, monkeypatch, capsys, system, release, command):
    monkeypatch.setattr(doctor.platform, "system", lambda: system)
    monkeypatch.setenv("PATH", "")
    os_release(monkeypatch, release)
    assert doctor.main([]) == 1
    assert "KO nmap : " + command in capsys.readouterr().out


def test_windows_chocolatey_fallback(healthy, monkeypatch, capsys):
    monkeypatch.setattr(doctor.platform, "system", lambda: "Windows")
    monkeypatch.setattr(shutil, "which", lambda name: "choco.exe" if name == "choco" else None)
    assert doctor.main([]) == 1
    assert "choco install nmap -y" in capsys.readouterr().out


@pytest.mark.parametrize("probe", [0, 1, "timeout", "missing"])
def test_windows_wsl_nmap_is_probed(healthy, monkeypatch, capsys, probe):
    monkeypatch.setattr(doctor.platform, "system", lambda: "Windows")
    monkeypatch.setattr(shutil, "which", lambda name: "wsl.exe" if name == "wsl" else None)
    calls = []

    def run(argv, **kwargs):
        calls.append(argv)
        assert kwargs["timeout"] == 10
        assert kwargs["stdin"] == subprocess.DEVNULL
        if probe == "timeout":
            raise subprocess.TimeoutExpired(argv, 10)
        if probe == "missing":
            raise FileNotFoundError("wsl unavailable")
        return SimpleNamespace(returncode=probe)

    monkeypatch.setattr(subprocess, "run", run)
    assert doctor.main([]) == (0 if probe == 0 else 1)
    out = capsys.readouterr().out
    assert calls == [["wsl", "nmap", "--version"]]
    assert ("OK nmap : wsl nmap" in out) == (probe == 0)


@pytest.mark.parametrize("system", ["Windows", "Darwin", "Linux"])
def test_missing_torch_keeps_checking(healthy, monkeypatch, capsys, system):
    monkeypatch.setattr(doctor.platform, "system", lambda: system)
    monkeypatch.setitem(sys.modules, "torch", None)
    assert doctor.main([]) == 1
    out = capsys.readouterr().out
    assert "KO torch" in out and "-m pip install torch" in out
    assert ("https://download.pytorch.org/whl/cpu" in out) == (system == "Linux")
    assert "KO appareil" in out
    assert "OK poids" in out and "OK nse-library" in out


def test_old_python_is_reported(healthy, monkeypatch, capsys):
    monkeypatch.setattr(doctor.sys, "version_info", (3, 9, 0))
    monkeypatch.setattr(doctor.platform, "system", lambda: "Windows")
    assert doctor.main([]) == 1
    assert "KO Python : 3.9.0" in capsys.readouterr().out


def test_incomplete_library_reports_local_wheel(healthy, capsys):
    (healthy.library / "scripts" / "demo.nse").unlink()
    assert doctor.main([]) == 1
    out = capsys.readouterr().out
    assert "KO nse-library" in out
    assert "--force-reinstall phronesis-nse" in out


def test_weights_hash_failure_is_reported(healthy, monkeypatch, capsys):
    monkeypatch.setattr(weights, "verify_model_dir", lambda path: ["model.safetensors"])
    assert doctor.main([]) == 1
    assert "KO poids : SHA-256" in capsys.readouterr().out


def test_missing_resolver_keeps_other_checks(healthy, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "nseft.weights", None)
    assert doctor.main([]) == 1
    out = capsys.readouterr().out
    assert "KO poids" in out and "aucun téléchargement" in out
    assert "OK nmap" in out and "OK nse-library" in out


def test_doctor_dispatch(healthy, monkeypatch):
    import nmap_select
    monkeypatch.setattr(doctor, "main", lambda argv: 1 if argv == [] else 99)
    assert nmap_select.main(["doctor"]) == 1

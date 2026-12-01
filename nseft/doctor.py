"""Diagnostic local de Phronesis, sans scan ni téléchargement."""
import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from nseft.library import resolve_library


def _install_command(package):
    system = platform.system()
    if system == "Windows":
        if shutil.which("choco") and not shutil.which("winget"):
            return f"choco install {package} -y"
        name = "Insecure.Nmap" if package == "nmap" else "Python.Python.3.12"
        return f"winget install --id {name} --exact"
    if system == "Darwin":
        return f"brew install {package}"
    release = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key in ("ID", "ID_LIKE"):
                release[key] = value.strip().strip("\"'")
    except OSError:
        pass
    managers = {
        "debian": "apt", "ubuntu": "apt", "fedora": "dnf", "arch": "pacman",
        "opensuse": "zypper", "opensuse-leap": "zypper",
        "opensuse-tumbleweed": "zypper", "suse": "zypper",
    }
    for distro in [release.get("ID", ""), *release.get("ID_LIKE", "").split()]:
        if distro in managers:
            manager = managers[distro]
            option = "-S" if manager == "pacman" else "install"
            return f"sudo {manager} {option} {package}"
    return f"Installer {package} avec le gestionnaire de paquets du système"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="phronesis doctor",
                                     description="Vérifie les dépendances sans scan ni téléchargement.")
    parser.parse_args(argv)
    checks = []

    def report(ok, name, detail):
        checks.append(ok)
        print(f"{'OK' if ok else 'KO'} {name} : {' '.join(str(detail).split())}")

    python = "python" if platform.system() == "Windows" else "python3"
    version = ".".join(map(str, sys.version_info[:3]))
    report(sys.version_info[:2] >= (3, 10), "Python",
           version if sys.version_info[:2] >= (3, 10)
           else f"{version} ; Python >= 3.10 requis ; {_install_command('python' if platform.system() in ('Windows', 'Darwin') else 'python3')}")
    try:
        import torch
    except Exception as exc:
        command = f"{python} -m pip install torch"
        if platform.system() == "Linux":
            command += " --index-url https://download.pytorch.org/whl/cpu"
        report(False, "torch", f"{exc} ; {command}")
        report(False, "appareil", "non vérifié : torch indisponible")
    else:
        report(True, "torch", torch.__version__)
        try:
            mps = getattr(getattr(torch, "backends", None), "mps", None)
            device = "cuda:0" if torch.cuda.is_available() else (
                "mps" if mps and mps.is_available() else "cpu")
            report(True, "appareil", device)
        except Exception as exc:
            report(False, "appareil", exc)

    try:
        from nseft.weights import resolve_model_dir, verify_model_dir
        model_dir = resolve_model_dir(download=False)
        if model_dir is None:
            raise FileNotFoundError("poids absents")
        bad = verify_model_dir(model_dir)
        if bad:
            raise ValueError(f"SHA-256 incorrect ou fichier absent : {', '.join(bad)}")
        report(True, "poids", "présents et vérifiés")
    except ImportError as exc:
        report(False, "poids", f"résolveur des poids indisponible ({exc}) ; aucun téléchargement")
    except Exception as exc:
        report(False, "poids",
               f"{exc} ; vérifier PHRONESIS_MODEL_DIR et les fichiers du modèle ; aucun téléchargement")

    native = shutil.which("nmap")
    nmap_ok = bool(native)
    location = "PATH"
    if not nmap_ok and platform.system() == "Windows" and shutil.which("wsl"):
        try:
            result = subprocess.run(["wsl", "nmap", "--version"], capture_output=True,
                                    stdin=subprocess.DEVNULL, timeout=10, check=False)
            nmap_ok = result.returncode == 0
            location = "wsl nmap"
        except (OSError, subprocess.TimeoutExpired):
            pass
    report(nmap_ok, "nmap", location if nmap_ok else _install_command("nmap"))

    try:
        library = resolve_library()
        available = (library is not None and (library / "nselib").is_dir()
                     and any((library / "scripts").glob("*.nse")))
        report(bool(available), "nse-library",
               "présente (scripts et nselib)" if available else
               f'absente ou incomplète ; {python} -m pip install --force-reinstall "CHEMIN_VERS_WHEEL.whl" (wheel local du lot A)')
    except OSError as exc:
        report(False, "nse-library", exc)
    return 0 if all(checks) else 1

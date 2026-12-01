"""Serveur MCP stdio pour Phronesis.

Expose un seul outil, ``suggest_scripts``, qui transmet un XML Nmap au CLI
``phronesis suggest`` et renvoie le classement des scripts NSE avec la commande
Nmap proposée. Le serveur ne lance jamais Nmap : il n'appelle le CLI qu'en mode
suggestion, sans ``--run``.

Variables d'environnement :

- ``PHRONESIS_PERSONAL_ROOT`` : racine sous laquelle ``personal_dir`` doit se
  trouver. Sans elle, tout ``personal_dir`` est refusé.
- ``PHRONESIS_CLI`` : chemin du CLI (exécutable ``phronesis`` ou fichier
  ``nmap_select.py``). Par défaut, ``nmap_select.py`` à la racine de ce dépôt.
- ``PHRONESIS_PYTHON`` : interpréteur utilisé pour un CLI ``.py``. Par défaut,
  celui qui exécute ce serveur.
- ``PHRONESIS_DEVICE`` : passé à ``--device`` (ex. ``cpu``). Par défaut, le
  choix du CLI.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import anyio

try:  # mcp >= 2 : FastMCP a été renommé MCPServer.
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError

MAX_XML_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 120
TOP_K_MIN, TOP_K_MAX = 1, 14
MAX_CANDIDATES = 14
REPO_ROOT = Path(__file__).resolve().parents[2]

__all__ = ["suggest_scripts", "ToolError", "server", "main"]


def _cli_command() -> tuple[list[str], Path | None]:
    """Renvoie la commande de base du CLI et son répertoire de travail."""
    configured = os.environ.get("PHRONESIS_CLI", "").strip()
    cli = Path(configured) if configured else REPO_ROOT / "nmap_select.py"
    if cli.suffix.lower() == ".py":
        if not cli.is_file():
            raise ToolError(f"CLI Phronesis introuvable : {cli.name} (voir PHRONESIS_CLI)")
        venv = REPO_ROOT / ".venv-grpo" / "Scripts" / "python.exe"  # torch du projet (sinon scores différents)
        default = str(venv) if venv.is_file() else sys.executable
        python = os.environ.get("PHRONESIS_PYTHON", "").strip() or default
        return [python, str(cli.resolve())], cli.resolve().parent
    return [str(cli)], None


def _check_personal_dir(personal_dir: str) -> Path:
    root_value = os.environ.get("PHRONESIS_PERSONAL_ROOT", "").strip()
    if not root_value:
        raise ToolError("personal_dir refusé : PHRONESIS_PERSONAL_ROOT n'est pas défini "
                        "sur le serveur, aucun dossier personnel n'est autorisé.")
    if "\x00" in personal_dir:
        raise ToolError("personal_dir refusé : caractère nul.")
    try:
        root = Path(root_value).expanduser().resolve(strict=True)
    except OSError:
        raise ToolError("personal_dir refusé : PHRONESIS_PERSONAL_ROOT n'existe pas.") from None
    candidate = Path(personal_dir).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        resolved = candidate.resolve(strict=True)
    except OSError:
        raise ToolError(f"personal_dir refusé : dossier introuvable ({personal_dir}).") from None
    if not resolved.is_relative_to(root):
        raise ToolError("personal_dir refusé : le dossier est hors de PHRONESIS_PERSONAL_ROOT.")
    if not resolved.is_dir():
        raise ToolError("personal_dir refusé : ce n'est pas un dossier.")
    return resolved


def _error_message(stderr: str, returncode: int) -> str:
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    useful = [line for line in lines
              if line.startswith("[ERR]") or "error:" in line.lower()]
    if not useful and lines:
        useful = [lines[-1]]
    detail = " | ".join(useful)[:500] or "aucun détail"
    return f"Phronesis a échoué (code {returncode}) : {detail}"


def _source(raw: str | None) -> str:
    if raw == "personal":
        return "personal"
    if raw in (None, "nmap-official"):
        return "official"
    return raw


def suggest_scripts(xml: str, top_k: int = 5, personal_dir: str | None = None) -> dict:
    """Classe les scripts NSE utiles pour un XML Nmap, sans rien exécuter."""
    if not isinstance(xml, str) or not xml.strip():
        raise ToolError("xml refusé : contenu vide ou non textuel.")
    data = xml.encode("utf-8")
    if len(data) > MAX_XML_BYTES:
        raise ToolError(f"xml refusé : {len(data)} octets, limite {MAX_XML_BYTES} octets.")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not TOP_K_MIN <= top_k <= TOP_K_MAX:
        raise ToolError(f"top_k refusé : entier entre {TOP_K_MIN} et {TOP_K_MAX} attendu.")

    base, cwd = _cli_command()
    args = base + ["suggest", "--xml", "-", "--json", "--no-color",
                   "--top-k", str(top_k), "--max-candidates", str(MAX_CANDIDATES)]
    if personal_dir:
        args += ["--personal-dir", str(_check_personal_dir(personal_dir))]
    device = os.environ.get("PHRONESIS_DEVICE", "").strip()
    if device:
        args += ["--device", device]

    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        proc = subprocess.run(args, input=data, capture_output=True, timeout=TIMEOUT_SECONDS,
                              cwd=cwd, env=env, shell=False, check=False)
    except subprocess.TimeoutExpired:
        raise ToolError(f"Phronesis n'a pas répondu en {TIMEOUT_SECONDS} s.") from None
    except OSError as exc:
        raise ToolError(f"Impossible de lancer le CLI Phronesis : {exc.strerror or exc}") from None

    stdout = proc.stdout.decode("utf-8", errors="replace")
    stderr = proc.stderr.decode("utf-8", errors="replace")
    if proc.returncode != 0:
        raise ToolError(_error_message(stderr, proc.returncode))

    results = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            raise ToolError("Sortie du CLI Phronesis illisible (JSON invalide).") from None
        results.append({
            "host": record.get("host"),
            "port": record.get("port"),
            "protocol": record.get("protocol"),
            "service": record.get("service"),
            "ranking": [{"script": row.get("script_id"),
                         "probability": row.get("probability"),
                         "source": _source(row.get("source"))}
                        for row in record.get("candidates", [])],
            "command": record.get("command"),
        })
    return {"results": results}


server = _Server("phronesis")


@server.tool(
    name="suggest_scripts",
    description=(
        "Classe les scripts Nmap NSE à lancer pour un scan, à partir de la sortie XML de "
        "Nmap (nmap -oX -). Renvoie, par port, le classement (script, probabilité, source "
        "personal ou official) et la commande Nmap proposée pour le premier script. "
        "N'exécute jamais Nmap. top_k entre 1 et 14 ; personal_dir doit être sous "
        "PHRONESIS_PERSONAL_ROOT."
    ),
)
async def _suggest_scripts_tool(xml: str, top_k: int = 5, personal_dir: str | None = None) -> dict:
    return await anyio.to_thread.run_sync(suggest_scripts, xml, top_k, personal_dir)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()

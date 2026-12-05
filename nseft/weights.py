"""Résolution et téléchargement des poids Phronesis.

Ordre de résolution du dossier des poids :

1. variable d'environnement ``PHRONESIS_MODEL_DIR`` ;
2. ``ship/hf`` puis ``model`` à la racine du dépôt (développement) ;
3. cache utilisateur : ``%LOCALAPPDATA%\\phronesis\\model`` sous Windows,
   ``$XDG_CACHE_HOME/phronesis/model`` ou ``~/.cache/phronesis/model`` ailleurs.

Si le dossier retenu ne contient pas ``model.safetensors``, ``ensure_weights``
télécharge les fichiers de ``MANIFEST`` depuis le dépôt Hugging Face, à la
révision ``REVISION``, puis vérifie leur SHA-256. Un dossier qui contient déjà
``model.safetensors`` n'est jamais modifié.

Régénérer le manifeste depuis un dossier de poids :
``python -m nseft.weights manifest ship/hf``
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ENV_VAR = "PHRONESIS_MODEL_DIR"
REPO_ID = "34zY/Phronesis"
REVISION = "6b5873e8929027dcebb783bb26b34eab4a53e241"
WEIGHTS_FILE = "model.safetensors"

# Fichiers nécessaires à l'inférence : nom -> (taille en octets, SHA-256).
MANIFEST = {
    "chat_template.jinja": (2561, "8aa40ce145adb73cb3a75194dc0224702a95850ec5275cabb728496bbd749fc6"),
    "config.json": (1341, "1c22f9a3b028027820f28d75d12a69e43d9c2e970195ac5984c4b68ef02f9a16"),
    "generation_config.json": (256, "5d96401f1e0cdfa5d5f5c99bbdaa04e2de719ae512d9570764c9c104ab0e052a"),
    "tokenizer.json": (11421892, "3fd169731d2cbde95e10bf356d66d5997fd885dd8dbb6fb4684da3f23b2585d8"),
    "tokenizer_config.json": (751, "e04b9955fe51b42cd5e3155cac468a3dc26b7a4f203f384d89789162fe2ee301"),
    "model.safetensors": (988097824, "87a0484bbc5192072333dab249189209265ceccbcba91afc0d8113a70b642950"),
}

ACCESS_HELP = (
    "accès refusé au dépôt Hugging Face {repo} (dépôt privé). "
    "Connectez-vous avec un compte autorisé : `hf auth login`, ou attendez la version publique. "
    "Vous pouvez aussi pointer {env} vers un dossier qui contient déjà les poids."
)


class WeightsError(RuntimeError):
    """Erreur de résolution ou de téléchargement, avec un message lisible."""


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def user_cache_dir() -> Path:
    # One folder per revision: a folder with weights is never modified, so an upgrade must not reuse an older one.
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "phronesis" / "model" / REVISION[:12]
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "phronesis" / "model" / REVISION[:12]


def has_weights(path: Path | None) -> bool:
    return path is not None and (Path(path) / WEIGHTS_FILE).is_file()


def model_dir_candidate(repo_root: Path | None = None) -> Path:
    """Dossier des poids retenu par l'ordre de résolution, qu'il soit rempli ou non."""
    configured = os.environ.get(ENV_VAR, "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    root = Path(repo_root) if repo_root else _repo_root()
    for candidate in (root / "ship" / "hf", root / "model"):
        if has_weights(candidate):
            return candidate
    return user_cache_dir()


def resolve_model_dir(download: bool = True, *, repo_root: Path | None = None) -> Path | None:
    """Renvoie le dossier des poids.

    Avec ``download=False``, ne télécharge jamais et renvoie None si les poids
    sont absents. Avec ``download=True``, télécharge et vérifie les poids
    manquants ; lève ``WeightsError`` en cas d'échec.
    """
    target = model_dir_candidate(repo_root)
    if has_weights(target):
        return target
    if not download:
        return None
    return ensure_weights(target)


def sha256_file(path: Path, chunk: int = 4 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def _hash_rows(target: Path) -> list[tuple[str, str, str]]:
    rows = []
    for name, (_, expected) in MANIFEST.items():
        path = Path(target) / name
        actual = sha256_file(path) if path.is_file() else "absent"
        rows.append((name, expected, actual))
    return rows


def verify_model_dir(path: Path) -> list[str]:
    """Fichiers du manifeste absents ou de mauvais SHA-256 dans ``path``, sans téléchargement."""
    return [name for name, expected, actual in _hash_rows(path) if actual != expected]


def _log(message: str) -> None:
    print(f"[INF] {message}", file=sys.stderr, flush=True)


def _download(target: Path) -> None:
    try:
        from huggingface_hub import hf_hub_download
        from huggingface_hub.errors import (EntryNotFoundError, GatedRepoError,
                                            HfHubHTTPError, LocalEntryNotFoundError,
                                            RepositoryNotFoundError, RevisionNotFoundError)
    except ImportError as exc:
        raise WeightsError(f"huggingface_hub est requis pour télécharger les poids ({exc}).") from None

    target.mkdir(parents=True, exist_ok=True)
    total = sum(size for size, _ in MANIFEST.values())
    _log(f"poids absents : téléchargement de {len(MANIFEST)} fichiers "
         f"({total / 1e6:.0f} Mo) depuis {REPO_ID} vers {target}")
    for index, (name, (size, _)) in enumerate(MANIFEST.items(), 1):
        _log(f"[{index}/{len(MANIFEST)}] {name} ({size / 1e6:.1f} Mo)")
        try:
            hf_hub_download(REPO_ID, name, revision=REVISION, local_dir=target)
        except (GatedRepoError, RepositoryNotFoundError):
            # Sans droit d'accès, le Hub répond 401 ou 404 pour un dépôt privé.
            raise WeightsError(ACCESS_HELP.format(repo=REPO_ID, env=ENV_VAR)) from None
        except (RevisionNotFoundError, EntryNotFoundError):
            raise WeightsError(f"fichier {name} introuvable à la révision {REVISION[:12]} "
                               f"du dépôt {REPO_ID}.") from None
        except LocalEntryNotFoundError:
            raise WeightsError("téléchargement impossible : pas de connexion au Hub Hugging Face "
                               f"(ou HF_HUB_OFFLINE actif). Définissez {ENV_VAR} vers un dossier "
                               "qui contient déjà les poids.") from None
        except HfHubHTTPError as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status in (401, 403):
                raise WeightsError(ACCESS_HELP.format(repo=REPO_ID, env=ENV_VAR)) from None
            raise WeightsError(f"téléchargement de {name} impossible (HTTP {status}).") from None
        except OSError as exc:
            raise WeightsError(f"écriture impossible dans {target} : {exc.strerror or exc}") from None


def ensure_weights(target: Path) -> Path:
    """Garantit que ``target`` contient les poids ; les télécharge et vérifie sinon."""
    target = Path(target)
    if has_weights(target):
        return target
    _download(target)
    _log("vérification SHA-256")
    bad = []
    for name, expected, actual in _hash_rows(target):
        if actual != expected:
            bad.append(name)
            path = target / name
            if path.is_file():
                path.unlink()
        _log(f"{'OK' if actual == expected else 'KO'} {name} {actual}")
    if bad:
        raise WeightsError(f"empreinte SHA-256 incorrecte pour {', '.join(bad)} ; fichiers supprimés, "
                           "relancez la commande pour les retélécharger.")
    _log(f"poids vérifiés dans {target}")
    return target


def _manifest(folder: str) -> int:
    rows = {name: (Path(folder, name).stat().st_size, sha256_file(Path(folder, name)))
            for name in MANIFEST}
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "manifest":
        raise SystemExit(_manifest(sys.argv[2]))
    print("usage: python -m nseft.weights manifest <dossier>", file=sys.stderr)
    raise SystemExit(2)

# Installation

Phronesis tourne en local, sur CPU. Il n'envoie aucun trafic réseau par lui-même et peut analyser un XML Nmap déjà collecté.

## Prérequis

| Usage | Ce qu'il faut |
|---|---|
| Analyser un XML existant | Python 3.10 minimum (3.11 testé), PyTorch, les dépendances du projet, les poids du modèle |
| Lancer un scan en direct | Tout ce qui précède, Nmap installé, autorisation explicite pour la cible |
| Scan en direct sous Windows | Nmap natif dans le PATH, ou WSL avec Nmap dans la distribution utilisée |

Le modèle Safetensors pèse environ 988 Mo, le GGUF Q8_0 environ 506 Mo. Un GPU n'est pas nécessaire pour analyser un XML. La RAM doit couvrir le modèle et le contexte envoyé.

## Configuration minimale

| Ressource | Minimum | Recommandé |
|---|---|---|
| Système | Windows 10, Linux ou macOS 64 bits | |
| Python | 3.10 | 3.11 |
| Processeur | x86-64 ou ARM64 pris en charge par PyTorch, 4 cœurs | 8 cœurs ou plus |
| RAM, Safetensors (`phronesis`, `suggest`) | 6 Go | 8 Go |
| RAM, GGUF via `llama.cpp` | 2 Go | 4 Go |
| Disque | 3 Go : poids Safetensors, PyTorch CPU, dépendances et bibliothèque NSE | 4 Go avec le GGUF |
| GPU | aucun | facultatif, CUDA |
| Nmap | seulement pour scanner en direct | |

Ces chiffres viennent d'une mesure réelle. Sur CPU, Phronesis charge les poids en float32 : le processus occupe 2,3 Go de RAM après chargement, avec un pic de 3,2 Go en notant un port à 14 candidats. Le serveur `llama.cpp` du GGUF culmine à 650 Mo. La machine de test est un Intel Core à 8 cœurs et 16 threads, sous Windows 11, avec Python 3.11 et PyTorch 2.6. La notation y prend une médiane de 1,7 à 2,6 s par port à 3 à 5 candidats, et environ 6,8 s à 14 candidats. Un processeur plus lent allonge ces temps sans changer les résultats.

!!! note "PyTorch s'installe à part"
    `requirements.txt` ne fixe pas PyTorch, pour ne pas casser une installation CUDA existante. Installez la version adaptée à votre machine depuis le [sélecteur officiel PyTorch](https://pytorch.org/get-started/locally/), puis le reste.

!!! tip "PyTorch sans GPU"
    Sous Linux, `pip install torch` télécharge par défaut une version CUDA volumineuse. Pour un CPU seul : `pip install torch --index-url https://download.pytorch.org/whl/cpu`. Sous Windows, la roue par défaut convient au CPU.

## Récupérer le code

```bash
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
```

Les poids ne sont pas dans le dépôt Git. Téléchargez-les depuis Hugging Face dans `ship/hf`, où Phronesis les cherche par défaut :

```bash
python -m pip install huggingface_hub
hf download 34zY/Phronesis --local-dir ship/hf
```

## Installer le paquet

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

=== "Linux et macOS"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

L'installation crée la commande `phronesis`. Vous pouvez aussi lancer le script directement avec `python nmap_select.py`.

## Où sont les fichiers

| Élément | Emplacement |
|---|---|
| Poids Safetensors, tokenizer et template de chat | `ship/hf/` |
| Poids alternatifs | `model/`, utilisé si `ship/hf/` est absent |
| Bibliothèque NSE livrée | `nse-library/` |
| Exemple de scan hors ligne | `examples/quickstart-scan.xml` |

!!! tip "Modèle ailleurs sur le disque"
    `--model-dir chemin/vers/le/dossier` pointe vers n'importe quel dossier contenant `model.safetensors`, `tokenizer.json` et `chat_template.jinja`. La fiche [:simple-huggingface: 34zY/Phronesis](https://huggingface.co/34zY/Phronesis) est encore privée : demandez l'accès depuis le [:fontawesome-brands-github: dépôt GitHub Phronesis](https://github.com/34zY/Phronesis).

## Vérifier l'installation

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Le modèle se charge, choisit un script ou `STOP`, puis affiche la commande Nmap correspondante sans l'exécuter. Cette commande n'envoie aucun trafic. Après le chargement du modèle, la notation prend sur CPU une médiane de 1,7 à 2,6 s par port à 3 à 5 candidats, et environ 6,8 s à 14 candidats.

Pour vérifier la bibliothèque NSE et son état :

```powershell
phronesis --catalog
phronesis update-db --check
```

`--catalog` liste les scripts disponibles. `update-db --check` vérifie l'intégrité de la bibliothèque locale, hash et manifest, sans lire le registre et sans rien modifier.

## Problèmes courants

| Symptôme | Cause probable | Solution |
|---|---|---|
| `modèle Phronesis introuvable` | Dossier `ship/hf/` absent ou incomplet | Passer `--model-dir` vers un dossier contenant les poids |
| `phronesis` inconnu après installation | Environnement virtuel non activé | Réactiver `.venv` ou lancer `python nmap_select.py` |
| Nmap introuvable sous Windows | Nmap n'est ni dans le PATH ni dans WSL | Installer Nmap, ou passer le XML déjà collecté |
| Analyse très lente | Exécution CPU, plusieurs ports | Réduire `--top`, ou utiliser un GPU avec `--device cuda` |
| Erreur CUDA au chargement | PyTorch installé sans CUDA | Réinstaller PyTorch avec la version CUDA adaptée |

## Étapes suivantes

- [Démarrage rapide](quickstart.md) pour obtenir une première décision.
- [Utilisation](guide/utilisation.md) pour les options et les formats de sortie.
- [Bibliothèque NSE](guide/bibliotheque-nse.md) pour ajouter des scripts et mettre à jour la base.

Le code et les suivis sont sur le [:fontawesome-brands-github: dépôt GitHub Phronesis](https://github.com/34zY/Phronesis). La fiche du modèle est sur [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).
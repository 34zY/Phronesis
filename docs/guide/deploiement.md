# Déploiement

## Matrice d'usage

| Parcours | Système et logiciel | Matériel |
|---|---|---|
| Analyser un XML avec Phronesis | Windows, Linux ou macOS x64 ; Python 3.10 minimum (3.11 testé) ; PyTorch ; dépendances de `requirements.txt` ; poids du modèle | CPU suffisant, GPU facultatif |
| Scan actif sous Linux | Éléments ci-dessus et Nmap natif | Réseau vers la cible autorisée |
| Scan actif sous Windows | Nmap natif dans le PATH, ou WSL et Nmap dans la distribution | Réseau depuis l'hôte ou depuis WSL |
| Servir le GGUF | llama.cpp avec `--jinja` | CPU ou GPU selon le build llama.cpp |

## Modèle et espace disque

- Safetensors : environ 988 Mo, utilisé par le wrapper.
- GGUF Q8_0 : environ 506 Mo, pour llama.cpp.
- Bibliothèque NSE : environ 25 Mo, dans `nse-library/`.
- Prévoyez de l'espace pour le modèle, le catalogue NSE et les résultats de scan.

Un GPU n'est pas nécessaire pour l'analyse d'un XML. Le benchmark CPU de la version précédente indique une médiane de 7,4 s par décision avec le Safetensors ; la version actuelle n'a pas encore été mesurée sur CPU. La mémoire disponible doit couvrir le modèle et le contexte envoyé.

## Installation

Installez PyTorch séparément, puis les dépendances du projet :

```powershell
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
```

Le modèle est fourni sous `ship/hf/`, avec `model/` en repli. Pour un autre emplacement, utilisez `--model-dir`. La bibliothèque NSE est fournie dans `nse-library/` ; pour une autre racine de bibliothèque, utilisez l'option `--datadir` de Phronesis.

## Bibliothèque et NMAPDIR

Le wrapper passe `NMAPDIR=nse-library/` au Nmap qui exécute le script. Cela permet à Nmap de trouver les scripts et le `nselib` fournis tout en gardant ses fichiers de données installés. Ne passez pas l'option `--datadir` de Nmap à la place : elle remplacerait aussi les fichiers de données de Nmap, pas seulement les scripts.

Sous Windows, Phronesis utilise le Nmap du PATH ; s'il passe par WSL, le chemin est converti en `/mnt/...`.

## Utilisation hors ligne

Une fois le modèle présent, l'analyse d'un XML ne nécessite aucun accès réseau. Elle ne lance pas Nmap et ne transmet rien à un service distant.

```powershell
phronesis --xml scan.xml --top 8
```

## Windows et WSL

Sous Windows, le wrapper utilise le Nmap du PATH et ne passe par WSL qu'en repli. Si c'est le cas, installez Nmap dans la distribution WSL utilisée et vérifiez que les chemins sont convertibles : le wrapper convertit les chemins du modèle et des scripts vers `/mnt/...`.

## Vérification

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

ou, sans installer la commande :

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Cette commande charge le modèle, affiche une proposition et n'exécute aucun script.
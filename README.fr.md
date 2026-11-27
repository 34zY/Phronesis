<div align="center">

<img src="docs/assets/phronesis-banner.webp" alt="Phronesis" width="760">

# Phronesis

**Le prochain script Nmap NSE qui vaut le coup**

![Licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Décision hors ligne](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Plateformes](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · **Français** · [Español](README.es.md) · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Fiche du modèle sur Hugging Face](https://huggingface.co/34zY/Phronesis) · [Documentation utilisateur](docs/index.md)

<img src="docs/assets/phronesis-suggest.gif" alt="Phronesis classant les scripts NSE port par port" width="720">

</div>

**Phronesis regarde ce que votre scan a déjà trouvé et vous dit quel script NSE lancer ensuite, ou `STOP` quand plus rien ne vaut le bruit généré.**

Vous lui donnez l'état du scan (ports ouverts, services reconnus, résultats déjà collectés) et une liste de scripts candidats. Il répond par un identifiant de script, ou par `STOP`. Le wrapper affiche ensuite la commande Nmap correspondante, sans la lancer.

## Soutenir le projet

Une étoile, un like ou un retour sur votre usage, ça aide déjà beaucoup.

- ⭐ Une étoile sur GitHub : [github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ Un like sur la fiche modèle : [34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors : [github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ Offrir un café : [buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## Configuration minimale

| Ressource | Minimum | Recommandé |
|---|---|---|
| Python | 3.10 | 3.11 |
| Processeur | 64 bits, 4 cœurs | 8 cœurs ou plus |
| RAM | 6 Go (2 Go avec le GGUF) | 8 Go |
| Disque | 3 Go | 4 Go avec le GGUF |
| GPU | aucun | facultatif |

Mesuré sur un CPU 8 cœurs : 2,6 Go de RAM une fois le modèle chargé, 3,6 Go en pic, 0,37 s par port en médiane. Le détail est dans [Installation](docs/installation.md#configuration-minimale).

## Démarrage rapide

```powershell
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
hf download 34zY/Phronesis --local-dir ship/hf
phronesis --xml examples/quickstart-scan.xml --top 8
```

Sous Linux ou macOS, activez l'environnement avec `source .venv/bin/activate`.

La dernière commande lit un XML de démonstration, sans aucun trafic réseau. Elle affiche le script retenu et la commande Nmap à lancer.

Les poids ne sont pas versionnés dans Git. `hf download` les dépose dans `ship/hf`, là où Phronesis les cherche par défaut. Pour un autre dossier, passez `--model-dir`.

## Directement derrière Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` demande à Nmap d'écrire son XML sur la sortie standard. Vous obtenez une ligne par port. `--format jsonl` donne un objet JSON par décision, `--commands` seulement les commandes Nmap.

## Bibliothèque NSE incluse

`nse-library/` contient 649 scripts et le `nselib` dont ils ont besoin : les 619 scripts officiels de Nmap 7.992 et des ajouts communautaires documentés. Phronesis s'en sert par défaut et ne va pas chercher de scripts ailleurs.

Le pool automatique contient les scripts officiels des catégories `safe`, `default`, `discovery`, `version`, `vuln`, `auth` et `info`, sauf ceux qui sont aussi risqués (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) ou `external`. Les scripts officiels risqués demandent `--allow-risky`, les scripts communautaires `--all-scripts` et les scripts `external` `--allow-external`. Les scripts personnels documentés et sûrs sont repris automatiquement dès que `--personal-dir` désigne leur dossier ; `--scripts` force n'importe quel identifiant listé. Voir la [bibliothèque NSE](docs/guide/bibliotheque-nse.md).

## Ce que fait l'outil

- Lit un XML Nmap existant et choisit un script par port, ou `STOP`.
- Accepte le XML sur l'entrée standard : `nmap ... -oX - cible | phronesis` fonctionne tel quel.
- Peut lancer lui-même une reconnaissance `-sV` sur une cible autorisée, puis proposer un script.
- N'exécute un script que si vous ajoutez `--run`.
- Liste toute la bibliothèque avec `phronesis --catalog`.
- Tourne en local, sur CPU. Le modèle pèse environ 988 Mo en Safetensors, 531 Mo en GGUF Q8_0.

## Résultats

171 contextes de laboratoire, même prompt et mêmes réglages pour chaque méthode :

| Méthode | Accord avec la meilleure action | Accord hors STOP | Regret moyen | STOP | Sorties invalides |
|---|---:|---:|---:|---:|---:|
| Toujours STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Règle simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87,1 %** | **61,4 %** | **0,000056** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25,7 % | 59,6 % | 0,0325 | 10,5 % | 1,2 % |
| Phronesis GGUF Q8_0, schéma JSON | 24,6 % | 59,6 % | 0,0209 | 9,4 % | 0 % |
| Oracle (plafond) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Le modèle Safetensors s'arrête sur les 114 contextes où `STOP` est le bon choix et trouve exactement le meilleur script dans 35 des 57 autres. La ligne GGUF simple passe par un parseur tolérant : en JSON strict, 54,4 % de ses réponses sont inexploitables.

Prudence avec ces chiffres : le modèle a vu ces contextes à l'entraînement. Sur 124 contextes qu'il n'a jamais vus, le top-1 tombe à 0,81 % et il ne répond plus jamais `STOP`. Autrement dit, il ne généralise pas encore à de nouveaux environnements. Tout le détail est dans le [benchmark](docs/benchmark.md).

## Utilisation

Analyser un XML que vous avez déjà :

```powershell
phronesis --xml chemin\vers\scan.xml --top 8
```

Scanner une cible pour laquelle vous avez une autorisation :

```powershell
phronesis 10.10.10.5 -p 80,443
```

Sous Windows, Phronesis utilise le Nmap du `PATH` et passe par WSL en repli. N'ajoutez `--run` que si vous voulez vraiment lancer le script proposé. Le [guide d'utilisation](docs/guide/utilisation.md) détaille toutes les options et les formats de sortie.

## Suggestions classées

`phronesis suggest` classe plusieurs scripts par port et affiche une probabilité pour chacun, scripts personnels compris.

```powershell
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Ces probabilités ne tiennent que sur des états proches du laboratoire d'entraînement, et elles ne sont pas calibrées. Quand un port a plus de candidats ou un prompt plus long que tout ce que le modèle a vu, `suggest` vous prévient. Les templates YAML servent à booster, exclure ou ajouter des scripts selon le service, le produit, le port ou les findings. Voir [Suggestions et templates](docs/guide/suggestions.md).

## Scripts personnels et mises à jour

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
phronesis update-db --check
phronesis update-db --source-dir .\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

Les scripts personnels documentés et sûrs sont repris automatiquement depuis leur dossier. `update-db` reconstruit la bibliothèque à part, vérifie chaque hash, sauvegarde l'ancienne version et sait revenir en arrière.

## Formats du modèle

- Safetensors, environ 988 Mo, utilisé par `phronesis` et `nmap_select.py`.
- GGUF Q8_0, environ 531 Mo, pour `llama.cpp` avec `--jinja`.

Le GGUF enveloppe parfois sa réponse dans des balises Markdown : prévoyez un parseur tolérant et vérifiez son comportement sur vos propres données. Un `json_schema` qui limite `action` aux candidats et à `STOP` ramène les sorties invalides à 0 % sur le test, sans rendre ses décisions meilleures pour autant.

## Documentation

- [Accueil](docs/index.md)
- [Installation](docs/installation.md)
- [Démarrage rapide](docs/quickstart.md)
- [Le modèle](docs/modele.md)
- [Benchmark](docs/benchmark.md)
- [Bibliothèque NSE](docs/guide/bibliotheque-nse.md)
- [Suggestions et templates](docs/guide/suggestions.md)
- [Utilisation](docs/guide/utilisation.md)
- [Comment ça marche](docs/guide/architecture.md)
- [Sécurité](docs/guide/securite.md)
- [Déploiement](docs/guide/deploiement.md)
- [Licence et liens](docs/guide/references.md)

## Limites

- Une suggestion ne vaut pas autorisation : la cible et le périmètre restent votre responsabilité.
- Le benchmark vient d'un laboratoire contrôlé, pas de missions réelles.
- `--run` lance vraiment les scripts proposés. Vérifiez la commande, le script et la cible avant.
- Un script NSE personnel est du code exécutable que vous fournissez vous-même.

## Licence

Le projet et le modèle sont publiés sous licence Apache 2.0. Voir `LICENSE`.

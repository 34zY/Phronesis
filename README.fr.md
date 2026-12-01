<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="website/assets/explainer-fr.svg" alt="Animation pas à pas : un état de scan entre, Phronesis classe les scripts NSE pour chaque port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**Le prochain script Nmap NSE qui vaut le coup**

![Licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Décision hors ligne](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Plateformes](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · **Français** · [Español](README.es.md) · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Fiche du modèle sur Hugging Face](https://huggingface.co/34zY/Phronesis) · [Documentation utilisateur](https://phronesis.34zy.red/)

<img src="website/assets/phronesis-suggest.gif" alt="Phronesis classant les scripts NSE port par port" width="720">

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

Mesuré sur un CPU 8 cœurs : 2,3 Go de RAM une fois le modèle chargé, 3,2 Go en pic, 1,7 à 2,6 s par port en médiane (3 à 5 candidats). Le détail est dans [Installation](https://phronesis.34zy.red/installation/#configuration-minimale).

## Démarrage rapide

Sous Linux, installez d'abord la version CPU de PyTorch : la version par défaut tire plusieurs Go de bibliothèques CUDA.

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

Sous Windows et macOS, `python -m pip install phronesis-nse` suffit.

```bash
phronesis doctor                      # vérifie Python, PyTorch, les poids, Nmap et la bibliothèque NSE
phronesis --xml scan.xml --top 8      # n'importe quel XML Nmap, par ex. : nmap -oX scan.xml -sV <cible>
```

Le premier lancement télécharge les poids du modèle (environ 1 Go) depuis Hugging Face, vérifie leur SHA-256 et les garde dans le cache utilisateur : `%LOCALAPPDATA%\phronesis\model` sous Windows, `~/.cache/phronesis/model` ailleurs. Définissez `PHRONESIS_MODEL_DIR` pour utiliser un dossier déjà présent. `phronesis doctor` ne télécharge jamais rien.

Une fois les poids en cache, Phronesis n'envoie aucun trafic et ne lance rien seul : il affiche la commande Nmap du script choisi. Nmap n'est nécessaire que pour les scans en direct :

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, ou Nmap dans WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## Directement derrière Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` demande à Nmap d'écrire son XML sur la sortie standard. Vous obtenez une ligne par port. `--format jsonl` donne un objet JSON par décision, `--commands` seulement les commandes Nmap.

## Bibliothèque NSE incluse

`nse-library/` contient 649 scripts et le `nselib` dont ils ont besoin : les 619 scripts officiels de Nmap 7.992 et des ajouts communautaires documentés. Phronesis s'en sert par défaut et ne va pas chercher de scripts ailleurs.

Le pool automatique contient les scripts officiels des catégories `safe`, `default`, `discovery`, `version`, `vuln`, `auth` et `info`, sauf ceux qui sont aussi risqués (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) ou `external`. Les scripts officiels risqués demandent `--allow-risky`, les scripts communautaires `--all-scripts` et les scripts `external` `--allow-external`. Les scripts personnels documentés et sûrs sont repris automatiquement dès que `--personal-dir` désigne leur dossier ; `--scripts` force n'importe quel identifiant listé. Voir la [bibliothèque NSE](https://phronesis.34zy.red/guide/bibliotheque-nse/).

## Ce que fait l'outil

- Lit un XML Nmap existant et choisit un script par port, ou `STOP`.
- Accepte le XML sur l'entrée standard : `nmap ... -oX - cible | phronesis` fonctionne tel quel.
- Peut lancer lui-même une reconnaissance `-sV` sur une cible autorisée, puis proposer un script.
- N'exécute un script que si vous ajoutez `--run`.
- Liste toute la bibliothèque avec `phronesis --catalog`.
- Tourne en local, sur CPU. Le modèle pèse environ 988 Mo en Safetensors, 506 Mo en GGUF Q8_0.

## Résultats

171 contextes de laboratoire que le teacher a vus à l'entraînement (in-sample), même prompt et mêmes réglages pour chaque ligne :

| Méthode | Accord avec la meilleure action | Accord hors STOP | Regret moyen | STOP | Sorties invalides |
|---|---:|---:|---:|---:|---:|
| Toujours STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Règle simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, classement (top 1)** | **87,1 %** | non mesuré | **0,000081** | 66,7 % | 0 % |
| Phronesis GGUF Q8_0, JSON strict | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, schéma JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oracle (plafond) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Le réglage à schéma JSON est celui à utiliser avec le GGUF : il supprime les sorties invalides. Sur 124 contextes que le modèle n'a jamais vus pour l'entraînement, le classement place le script strictement optimal en tête dans 13,7 % des cas, et un script utile (récompense au-dessus de 0,01 du maximum) dans le top 3 pour 76 % des 80 contextes qui en ont un. `STOP` est juste sur 7 contextes sur 44 où rien ne vaut d'être lancé : c'est le point faible. Ces 124 contextes ont aussi servi à choisir cette version, donc il faut y voir un contrôle, pas une validation. Tout le détail est dans le [benchmark](https://phronesis.34zy.red/benchmark/).

## Utilisation

Analyser un XML que vous avez déjà :

```powershell
phronesis --xml chemin\vers\scan.xml --top 8
```

Scanner une cible pour laquelle vous avez une autorisation :

```powershell
phronesis 10.10.10.5 -p 80,443
```

Sous Windows, Phronesis utilise le Nmap du `PATH` et passe par WSL en repli. N'ajoutez `--run` que si vous voulez vraiment lancer le script proposé. Le [guide d'utilisation](https://phronesis.34zy.red/guide/utilisation/) détaille toutes les options et les formats de sortie.

## Suggestions classées

`phronesis suggest` classe plusieurs scripts par port et affiche une probabilité pour chacun, scripts personnels compris.

```powershell
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Ces probabilités ne tiennent que sur des états proches du laboratoire d'entraînement, et elles ne sont pas calibrées. Quand un port a plus de candidats ou un prompt plus long que tout ce que le modèle a vu, `suggest` vous prévient. Les templates YAML servent à booster, exclure ou ajouter des scripts selon le service, le produit, le port ou les findings. Voir [Suggestions et templates](https://phronesis.34zy.red/guide/suggestions/).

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
- GGUF Q8_0, environ 506 Mo, pour `llama.cpp` avec `--jinja`.

Sans grammaire, le GGUF écrit parfois une réponse invalide (8,2 % des contextes de test). Un `json_schema` qui limite `action` aux candidats et à `STOP` ramène les sorties invalides à 0 % et l'accord à 94,2 % sur le test. Utilisez-le.

## MCP et skill Claude

Utilisez Phronesis depuis Claude pour classer les scripts NSE d’un XML Nmap sans exécuter de scan. L’installation du connecteur et du skill est décrite dans le [guide MCP](https://phronesis.34zy.red/mcp/).

## Documentation

- [Accueil](https://phronesis.34zy.red/)
- [Installation](https://phronesis.34zy.red/installation/)
- [Démarrage rapide](https://phronesis.34zy.red/quickstart/)
- [Le modèle](https://phronesis.34zy.red/modele/)
- [Benchmark](https://phronesis.34zy.red/benchmark/)
- [Bibliothèque NSE](https://phronesis.34zy.red/guide/bibliotheque-nse/)
- [Suggestions et templates](https://phronesis.34zy.red/guide/suggestions/)
- [Utilisation](https://phronesis.34zy.red/guide/utilisation/)
- [Comment ça marche](https://phronesis.34zy.red/guide/architecture/)
- [Sécurité](https://phronesis.34zy.red/guide/securite/)
- [Déploiement](https://phronesis.34zy.red/guide/deploiement/)
- [Licence et liens](https://phronesis.34zy.red/guide/references/)

## Limites

- Une suggestion ne vaut pas autorisation : la cible et le périmètre restent votre responsabilité.
- Le benchmark vient d'un laboratoire contrôlé, pas de missions réelles.
- `STOP` est faible sur les environnements nouveaux : juste sur 7 contextes frais sur 44 qui n'exigent aucun script.
- `--run` lance vraiment les scripts proposés. Vérifiez la commande, le script et la cible avant.
- Un script NSE personnel est du code exécutable que vous fournissez vous-même.

## Licence

Le projet et le modèle sont publiés sous licence Apache 2.0. Voir `LICENSE`.

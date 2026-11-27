# Démarrage rapide

Trois commandes suffisent pour voir Phronesis choisir un script sur un XML de démonstration, sans trafic réseau.

!!! info "Avant de commencer"
    Python 3.10 minimum (3.11 testé), PyTorch et les dépendances doivent être installés. Si ce n'est pas fait, suivez [l'installation](installation.md).

## 1. Premier essai hors ligne

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Phronesis lit les faits déjà connus du scan, choisit au plus un script par port, ou répond `STOP`, puis affiche la commande Nmap correspondante. `--top 8` limite la liste de candidats envoyée au modèle.

!!! warning "Rien n'est exécuté"
    Par défaut, la commande affiche une proposition. Aucun script NSE n'est lancé. `--run` exécute réellement les scripts choisis.

## 2. Analyser votre propre scan

=== "XML existant"

    ```powershell
    phronesis --xml chemin\vers\scan.xml --top 8
    ```

    Le résultat donne le script choisi et la commande Nmap prête à copier.

=== "Depuis le pipe"

    ```powershell
    nmap -Pn -sV -oX - 10.10.10.5 | phronesis
    ```

    `-oX -` est obligatoire pour que Nmap écrive du XML sur la sortie standard. `phronesis` affiche une ligne par port.

=== "Scan direct"

    ```powershell
    phronesis 10.10.10.5 -p 80,443
    ```

    Cette forme lance une reconnaissance `-sV`, puis demande une décision par port. Sous Windows, Phronesis utilise le Nmap présent dans le PATH et passe par WSL en repli. Utilisez-la uniquement sur une cible autorisée.

## 3. Choisir le format de sortie

```powershell
phronesis --xml scan.xml --format jsonl   # un objet JSON par décision
phronesis --xml scan.xml --table          # tableau lisible
phronesis --xml scan.xml --commands       # commandes Nmap seules
```

Ces sorties servent à brancher Phronesis sur un script d'orchestration.

## 4. Voir le classement complet

Le mode par défaut renvoie une action. `suggest` note chaque candidat et affiche les probabilités :

```powershell
phronesis suggest --xml examples/quickstart-scan.xml --top-k 5
```

En texte, chaque ligne donne le rang, le script, une probabilité conditionnelle à la liste fournie. `--explain` ajoute les raisons, quand un template a modifié le score. `--format jsonl` ajoute le score brut et le champ `calibrated`, qui vaut `false` tant que la calibration sur des contextes hors entraînement n'est pas faite.

!!! tip "Aller plus loin"
    [Suggestions et templates](guide/suggestions.md) couvre les profils, les seuils et les règles personnalisées. [Bibliothèque NSE](guide/bibliotheque-nse.md) explique comment ajouter vos scripts et mettre à jour la base.

## Tous les cas d'usage

| Cas | Commande | Ce que ça fait |
|---|---|---|
| XML existant | `phronesis --xml scan.xml` | Une décision par port |
| Depuis un XML stocké | `cat scan.xml` puis `phronesis` (pipe, voir plus bas) | Lit le XML sur l'entrée standard |
| Depuis Nmap | `nmap -Pn -sV -oX -` puis `phronesis` (pipe) | Enchaîne le scan et la décision |
| Reconnaissance puis choix | `phronesis 10.10.10.5 -p 80,443` | Lance `-sV`, puis propose un script |
| Exécution réelle | `phronesis --xml scan.xml --run` | Exécute les scripts choisis |
| Classement | `phronesis suggest --xml scan.xml --top-k 5` | Note les candidats et affiche les probabilités |
| Classement exhaustif | `phronesis suggest --xml scan.xml --all-candidates` | Note tout le pool, sans plafond de préfiltre |
| Sortie machine | `phronesis --xml scan.xml --format jsonl` | Un objet JSON par décision |
| Tableau lisible | `phronesis --xml scan.xml --table` | Sortie en colonnes |
| Commandes seules | `phronesis --xml scan.xml --commands` | Aucune décision, juste les commandes Nmap |
| Catalogue | `phronesis --catalog` | Liste la bibliothèque NSE |
| Intégrité | `phronesis update-db --check` | Vérifie la bibliothèque locale |
| Mise à jour simulée | `phronesis update-db --dry-run --source-dir D:\nse-scripts` | Prépare la mise à jour sans écrire |
| Scripts persos | `phronesis --xml scan.xml --personal-dir .\mes-scripts` | Inclut les scripts documentés et sûrs |
| Index perso | `phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl` | Écrit le catalogue de vos scripts |
| Templates | `phronesis suggest --xml scan.xml --templates templates` | Applique vos règles de boost, exclusion, ajout |
| Sans templates | `phronesis --xml scan.xml --no-templates` | Ignore tous les templates |
| Profil | `phronesis --xml scan.xml --profile templates\example-profile.yaml` | Charge des valeurs par défaut |
| Version | `phronesis --version` | Affiche la version |

Les deux formes avec pipe, exactement telles qu'elles s'écrivent :

```bash
cat scan.xml | phronesis
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

Sous PowerShell, `Get-Content scan.xml | phronesis` fonctionne aussi.

Quelques combinaisons utiles :

```powershell
# Les 5 meilleurs candidats, avec les raisons issues des templates
phronesis suggest --xml scan.xml --templates templates --top-k 5 --explain

# Tout le pool, en JSON, pour un script d'orchestration
phronesis suggest --xml scan.xml --all-candidates --format jsonl > decisions.jsonl

# Scripts persos, classement restreint aux scripts sûrs
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 3

# Mode une action, exécution comprise, sur une cible autorisée uniquement
phronesis 10.10.10.5 -p 80,443 --run
```

!!! danger "Trafic réel"
    `phronesis 10.10.10.5` et `--run` envoient du trafic et exécutent des scripts NSE. Les commandes `--xml`, `cat ... | phronesis` et `phronesis --catalog` travaillent hors ligne, sans trafic.

## Récapitulatif

| Commande | Effet |
|---|---|
| `phronesis --xml scan.xml` | Une décision par port, affichage seul |
| `phronesis --xml scan.xml --run` | Exécute les scripts choisis |
| `phronesis suggest --xml scan.xml --top-k 5` | Classement des candidats avec probabilités |
| `phronesis --catalog` | Liste la bibliothèque NSE |
| `phronesis update-db --check` | Vérifie l'intégrité de la bibliothèque locale, sans modifier |

!!! danger "Périmètre et autorisation"
    Phronesis ne vérifie ni la cible ni votre autorisation. `--run` et le scan direct envoient du trafic réel. Vérifiez la cible, la commande et le périmètre avant toute exécution.
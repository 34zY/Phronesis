# Utilisation

## Analyse hors ligne

À partir d'un XML Nmap existant :

```powershell
phronesis --xml .\scan.xml --top 8
```

Le XML évite d'exécuter Nmap pour l'analyse. Le modèle et la bibliothèque NSE restent nécessaires.

## Pipe Nmap

```powershell
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` est obligatoire : Nmap doit écrire du XML sur stdout. `phronesis` lit ce XML et affiche une ligne par port. Le pipe fonctionne aussi avec `--xml -`.

Sous PowerShell 5.1, le pipe peut réencoder le XML. Si l'erreur apparaît, utilisez `cmd /c` ou exécutez le pipe dans WSL.

## Scan en laboratoire

```powershell
phronesis 192.0.2.10 -p 80,443
```

L'exemple utilise une adresse réservée à la documentation. Pour votre laboratoire, remplacez-la par une cible dont vous contrôlez le périmètre.

Le wrapper lance une reconnaissance `-sV`, puis propose un script par port. `--run` exécute les scripts proposés. Examinez la commande, le script et la cible avant de l'utiliser.

## Formats de sortie

- Par défaut, une ligne par port : `host:port/tcp [service] script`.
- `--format jsonl` ou `-json` : un objet JSON par décision.
- `--commands` : uniquement les commandes Nmap.
- `--table` : tableau lisible sur terminal.
- `--silent` : masque les messages `[INF]`, garde les résultats et les erreurs.

Exemples :

```powershell
phronesis --xml scan.xml --format jsonl
phronesis --xml scan.xml --table
nmap -Pn -sV -oX - 10.10.10.5 | phronesis --commands
```

Les messages `[INF]`, `[WRN]` et `[ERR]` vont sur stderr. Les résultats vont sur stdout, ce qui permet de les rediriger ou de les parser.

Exemple de sortie par défaut :

```text
192.0.2.10:80/tcp [http] http-title
192.0.2.10:443/tcp [https] STOP
```

`STOP` signifie qu'aucun script du pool ne vaut son coût pour ce port.

## Codes de sortie

| Code | Signification |
|---:|---|
| 0 | Succès |
| 1 | Erreur, par exemple modèle introuvable ou échec d'exécution |
| 2 | Argument invalide, XML illisible ou entrée standard vide |

## Options utiles

| Option | Effet |
|---|---|
| `--xml FICHIER` | Analyse un XML existant, ou `-` pour stdin |
| `-p PORTS` | Limite les ports de la reconnaissance de base |
| `--top N` | Limite le nombre de candidats envoyés au modèle |
| `--scripts LISTE` | Force une liste de candidats |
| `--allow-risky` | Autorise les scripts officiels intrusive, brute, dos, exploit, malware et fuzzer |
| `--all-scripts` | Ajoute les scripts communautaires sûrs au pool automatique |
| `--allow-external` | Autorise les scripts qui contactent un tiers |
| `--method` | Moteur du mode une action : `sequence` ou `generative`. `suggest` utilise toujours `sequence` |
| `--no-templates` | Ignore tous les templates de suggestions |
| `--datadir DOSSIER` | Utilise une autre racine de bibliothèque NSE |
| `--model-dir DOSSIER` | Indique un autre dossier de modèle |
| `--device cpu|cuda:0` | Choix du matériel d'inférence |
| `--timeout SECONDES` | Timeout des commandes Nmap |
| `--run` | Exécute les scripts proposés |
| `-o FICHIER` | Écrit les résultats dans un fichier |
| `-nc` | Désactive les couleurs |
| `-v` | Affiche les commandes et détails |

## Choix des candidats

`--top` limite le nombre de candidats envoyés au modèle. `--scripts` force une liste précise. Sans option, le wrapper construit une liste à partir du service et du port.

Le pool automatique ne contient que les scripts officiels dont les catégories touchent `safe`, `default`, `discovery`, `version`, `vuln`, `auth` ou `info`. Les scripts risqués demandent `--allow-risky`, les scripts communautaires `--all-scripts`, les scripts externes `--allow-external`. Un script personnel documenté et sûr s'ajoute automatiquement dès que `--personal-dir` désigne son dossier. `--scripts` force une liste précise sans appliquer ces filtres. Voir la [bibliothèque NSE](bibliotheque-nse.md).

## Scripts personnels

Un dossier personnel s'active avec `--personal-dir`, ou `personal_dir` dans un profil ; c'est ce qui déclenche l'inclusion automatique des scripts documentés et sûrs. La variable `NSE_PERSONAL` sert seulement à retrouver un script passé par `--scripts`. Phronesis utilise le Nmap présent dans le PATH ; sous Windows, si Nmap n'est pas installé nativement, il passe par WSL, donc utilisez des chemins visibles depuis WSL.

Les scripts personnels sont pris en compte à partir de leur description. Vérifiez leur contenu avant toute exécution : ce sont des programmes exécutables, pas de simples données.
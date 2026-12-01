# Benchmark

## Ce qui a été comparé

Cinq lignes de comparaison, sur les mêmes 171 contextes. Les deux premières ne passent pas par le modèle, les suivantes utilisent le même prompt et les mêmes paramètres :

- **STOP systématique** : ne lance jamais de script.
- **Règle simple** : priorité fixe parmi les candidats, `STOP` si aucun ne correspond.
- **Phronesis Safetensors** : le modèle utilisé par `nmap_select.py` et le chemin `suggest`.
- **Phronesis GGUF Q8_0** : le format portable pour llama.cpp, en JSON strict ou avec `json_schema`.
- **Oracle** : la meilleure action observée pour chaque contexte. C'est un plafond théorique, pas une méthode exécutable.

Le jeu contient 171 contextes de laboratoire, répartis en 57 familles et 3 états par famille. Pour 114 contextes, la meilleure décision est `STOP`. Pour 57, une action apporte un gain. Le décodage est glouton, avec 32 tokens et une graine fixe.

Le **regret** est la différence entre la récompense de la meilleure action et celle de l'action choisie. Plus il est bas, mieux c'est. La colonne **Accord hors STOP** ne compte que les 57 contextes où une action est utile. Une **sortie invalide** est une réponse qui n'est pas un identifiant fourni ni `STOP`.

## Résultats

Version actuelle, mesurée en ligne de sortie (in-sample, les contextes ont servi à l'entraînement) :

| Méthode | Accord avec l'action optimale | Accord hors STOP | Regret moyen | STOP | Sorties invalides |
|---|---:|---:|---:|---:|---:|
| STOP systématique | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Règle simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, classement (top 1)** | **87,1 %** | non mesuré | **0,000081** | 66,7 % | 0 % |
| Phronesis Safetensors, génération libre | 94,3 % des réponses valides | non mesuré | non mesuré | non mesuré | 8,2 % |
| Phronesis GGUF Q8_0, JSON strict | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, schéma JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oracle (plafond, non exécutable) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Latence sur CPU (16 threads, 64 Go de RAM), version actuelle : médiane 2,5 s pour le Safetensors (153 contextes de test), médiane 1,7 s et p95 1,9 s pour le GGUF (171 contextes). La version précédente donnait 7,4 s en médiane pour le Safetensors et 1,8 s pour le GGUF, sur un CPU de 16 threads et 64 Go de RAM. Sur GPU (RTX 4070 Ti SUPER), la médiane de notation par contexte est de 0,56 s sur le test.

## Lecture

Avec `json_schema`, le GGUF choisit l'action optimale sur 94,2 % des contextes et ne produit aucune sortie invalide. Sans schéma, 8,2 % de ses réponses ne sont pas utilisables, à cause des fences Markdown ou d'un identifiant inventé. Le chemin `suggest` et la génération libre donnent la même décision sur chaque réponse valide du test.

Le STOP systématique obtient 66,7 % d'accord uniquement parce que 114 contextes sur 171 ont `STOP` comme bonne réponse. Il ne trouve aucune des 57 actions utiles. La règle simple ne s'arrête jamais et trouve rarement la bonne action, mais son regret reste meilleur que celui du STOP systématique.

Le taux de `STOP` de 66,7 % reflète la composition du jeu. Il ne signifie pas qu'un tiers des scans peut être évité en pratique.

## Limites

- **Ce n'est pas un test de généralisation.** Les 171 contextes ont servi à l'entraînement. Le benchmark mesure des situations déjà vues.
- Le laboratoire est contrôlé : services et versions connus, pas d'engagements clients.
- Run unique, avec une seule graine et un décodage glouton.
- Les latences dépendent de la machine et de sa charge.
- Les deux formats partagent les mêmes poids, mais la quantification Q8_0 change les décisions tant que la grammaire n'est pas imposée.
- Le benchmark mesure le modèle sur des jeux de candidats fixés. La bibliothèque livrée peut proposer d'autres candidats en usage réel.

## Vérification rapide

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Cette commande vérifie que le modèle se charge et choisit un script sur le XML de démonstration, sans trafic réseau. Ce n'est pas une reproduction du tableau.

!!! note "Données de reproduction"
    Les contextes d'entraînement et d'évaluation ne sont pas publiés dans le dépôt. Les commandes de mesure de cette page documentent le protocole. Les résultats bruts sont dans `reports/`.

## Suggestions classées

Le chemin `phronesis suggest` note chaque candidat de la liste avec le même modèle, puis normalise les scores.

Mesures obtenues, température 1,0 (valeur livrée). Le split de test vient du corpus de distillation : ces chiffres sont **in-sample**.

| Split | Contextes | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Médiane (GPU) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 à 91,2) | 0,921 | 0,9997 | 0,286 | 0,150 | 0,063 | 66,7 % | 0,000081 | 0,56 s |

Sur le test, l'accord top-1 entre le classement par séquence et la génération est de 100 % sur les réponses valides : le classement reproduit la décision du mode une action. Le NDCG reste proche de 1 parce que les récompenses des candidats sont très resserrées ; l'écart utile se lit dans le top-1, le MRR et le regret.

## Hors entraînement

Les 171 contextes du test sont dans le corpus de distillation. Pour mesurer autre chose, 124 contextes ont été pris dans `rlvr-53`, `rlvr-real` et `rlvr-synth`, absents des lignes de distillation. La preuve de non-recouvrement est exacte : zéro identité commune avec les lignes distillées. Dix-neuf contextes restent proches après masquage de l'hôte, du port et du service.

Ces 124 contextes ont servi à diagnostiquer la version précédente, puis à choisir la version actuelle. Ce ne sont donc plus un jeu de validation propre : ils servent de contrôle.

| Jeu | Contextes | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,921 | 0,9997 | 0,286 | 0,063 | 66,7 % | 0,000081 |
| frais, contrôle | 124 | **13,7 %** | 0,368 | 0,596 | 2,625 | 0,216 | 9,7 % | 0,127 |

Sur ces 124 contextes, 80 ont au moins un script utile (récompense au-dessus de 0,01 du maximum) et 44 n'en ont aucun. Mesurés sur les 124, en prenant le script utile le mieux classé :

| Métrique | Valeur |
|---|---:|
| Script utile en top 1 | 65,0 % |
| Script utile en top 3 | 76,3 % |
| Script utile en top 5 | 92,5 % |
| `STOP` choisi là où rien n'est utile | 7 sur 44 |
| `STOP` choisi là où un script est utile | 2 sur 80 |

Le top-1 strict est bas parce que le script exact optimal n'est qu'un choix parmi plusieurs raisonnables sur ces états. Le classement tient mieux que le top-1 strict. La décision d'arrêt reste la faiblesse : le modèle propose des scripts là où un humain s'arrêterait.

Le fichier livré `nseft/calibration.json` reste à `calibration_scope: none`, température 1.0, `calibrated: false`. Sur le contrôle, la température qui minimise la NLL est 3,0 ; elle ramène l'ECE de 0,216 à 0,043 sans changer le top-1. Elle n'est pas livrée, car ces contextes ont déjà servi à choisir le modèle.

Conséquence pratique : les probabilités affichées n'ont de sens que sur des états proches du laboratoire du corpus d'entraînement. Sur une cible ou un environnement inconnu, la recommandation n'est pas fiable.

!!! warning "Garde-fou"
    `phronesis suggest` signale chaque port dont l'état sort de la plage du corpus d'entraînement, soit plus de 14 candidats ou plus de 1 572 jetons de prompt. La sortie JSONL porte alors `"in_training_range": false` et un avertissement résume le nombre de ports concernés.

```powershell
python scripts\benchmark_suggestions.py --split-dir data\rlvr-full\prepared --split test --generation
python scripts\benchmark_phronesis.py --split test --model-dir ship\hf --gguf ship\hf\phronesis-q8_0.gguf --json-schema

python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --generation --tag fresh
```

!!! warning "La calibration écrit `nseft/calibration.json` par défaut"
    `calibrate_probabilities.py` remplace le fichier livré si `--output` n'est pas précisé. Le fichier livré indique `calibration_scope: none` et une température de 1.0. Un ajustement in-sample change les probabilités affichées : gardez `--output` vers un fichier séparé tant que le jeu frais n'est pas validé.

`benchmark_suggestions.py` écrit `reports/<tag>-<split>.json`, `.md`, `.csv` et les scores par contexte. `benchmark_phronesis.py` mesure le GGUF via `llama-server`, avec ou sans `--json-schema`. `calibrate_probabilities.py` ajuste la température sur la validation et écrit `nseft/calibration.json` si on le lui demande.

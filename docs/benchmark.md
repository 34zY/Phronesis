# Benchmark

## Ce qui a été comparé

Cinq lignes de comparaison, sur les mêmes 171 contextes. Les deux premières ne passent pas par le modèle, les deux suivantes utilisent le même prompt et les mêmes paramètres :

- **STOP systématique** : ne lance jamais de script.
- **Règle simple** : priorité fixe parmi les candidats, `STOP` si aucun ne correspond.
- **Phronesis Safetensors** : le modèle utilisé par `nmap_select.py`.
- **Phronesis GGUF Q8_0** : le format portable pour llama.cpp.
- **Oracle** : la meilleure action observée pour chaque contexte. C'est un plafond théorique, pas une méthode exécutable.

Le jeu contient 171 contextes de laboratoire, répartis en 57 familles et 3 états par famille. Pour 114 contextes, la meilleure décision est `STOP`. Pour 57, une action apporte un gain. Le décodage est glouton, avec 32 tokens et une graine fixe.

Le **regret** est la différence entre la récompense de la meilleure action et celle de l'action choisie. Plus il est bas, mieux c'est. La colonne **Accord hors STOP** ne compte que les 57 contextes où une action est utile. Une **sortie invalide** est une réponse qui n'est pas un identifiant fourni ni `STOP`.

## Résultats

| Méthode | Accord avec l'action optimale | Accord hors STOP | Regret moyen | STOP | Sorties invalides |
|---|---:|---:|---:|---:|---:|
| STOP systématique | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Règle simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87,1 %** | **61,4 %** | **0,000056** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25,7 % | 59,6 % | 0,0325 | 10,5 % | 1,2 % |
| Phronesis GGUF Q8_0, schéma JSON | 24,6 % | 59,6 % | 0,0209 | 9,4 % | 0 % |
| Oracle (plafond, non exécutable) | 100 % | 100 % | 0 | 66,7 % | 0 % |

La latence est mesurée par décision, sans échauffement, sur un CPU 16 threads avec 64 Go de RAM. Le Safetensors prend une médiane de 7,4 s et un p95 de 8,5 s. Le GGUF prend une médiane de 1,8 s et un p95 de 2,3 s.

## Lecture

Le modèle Safetensors s'arrête sur les 114 contextes où `STOP` est optimal et ne s'arrête jamais sur les 57 contextes actionnables. Sur ces 57, il choisit l'action exactement optimale 35 fois. Les autres choix restent proches de l'optimum, d'où un regret moyen de 0,000056.

Le STOP systématique obtient 66,7 % d'accord uniquement parce que 114 contextes sur 171 ont `STOP` comme bonne réponse. Il ne trouve aucune des 57 actions utiles. La règle simple ne s'arrête jamais et trouve rarement la bonne action, mais son regret reste meilleur que celui du STOP systématique.

Le GGUF Q8_0 n'est pas un équivalent décisionnel du Safetensors. La ligne du tableau utilise un parseur tolérant, qui retire les fences Markdown. En JSON strict, 54,4 % de ses sorties ne sont pas parsables. Même avec le parseur tolérant, il s'arrête rarement et son regret reste 0,0325.

Le taux de `STOP` de 66,7 % reflète la composition du jeu. Il ne signifie pas qu'un tiers des scans peut être évité en pratique.

## Limites

- **Ce n'est pas un test de généralisation.** Les 171 contextes ont servi à l'entraînement du modèle. Le benchmark mesure des situations déjà vues.
- Le laboratoire est contrôlé : services et versions connus, pas d'engagements clients.
- Run unique, avec une seule graine et un décodage glouton.
- Les latences dépendent de la machine et de sa charge.
- Les deux formats partagent les mêmes poids, mais la quantification Q8_0 change les décisions.
- Le benchmark mesure le modèle sur des jeux de candidats fixés. La bibliothèque livrée peut proposer d'autres candidats en usage réel.

## Vérification rapide

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Cette commande vérifie que le modèle se charge et choisit un script sur le XML de démonstration, sans trafic réseau. Ce n'est pas une reproduction du tableau.

!!! note "Données de reproduction"
    Les contextes d'entraînement et d'évaluation ne sont pas publiés dans le dépôt. Les commandes de mesure de cette page documentent le protocole. Les résultats bruts sont dans `reports/`.

## Suggestions classées

Le chemin `phronesis suggest` note chaque candidat de la liste avec le même modèle, puis normalise les scores. Les commandes qui le mesurent hors ligne, sans trafic réseau, sont regroupées plus bas, dans la section « Hors entraînement ».

Mesures obtenues, température 1,0 (valeur livrée). Les deux splits viennent du corpus de distillation : ces chiffres sont **in-sample**.

| Split | Contextes | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Médiane |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 à 91,2) | 0,936 | 0,9999 | 0,587 | 0,233 | 0,120 | 66,7 % | 0,000056 | 12,7 s |
| validation | 147 | 86,39 % (81,6 à 91,2) | 0,932 | 0,9999 | 0,565 | 0,237 | 0,123 | 66,7 % | 0,000039 | 16,1 s |

Ces médianes datent du calcul en bfloat16. Sur CPU, le modèle tourne désormais en float32. Sur les 171 contextes du test, le top-1, le MRR, le STOP et le regret ne bougent pas, le NLL passe de 0,587 à 0,589, et la médiane descend à 0,37 s par contexte (`reports/suggestions-test-fp32-test.json`).

Sur le test, l'accord top-1 entre le classement par séquence et la génération est de 100 % sur 171 contextes, sans sortie invalide : le classement reproduit exactement la décision du mode une action. Le NDCG reste proche de 1 parce que les récompenses des candidats sont très resserrées, l'écart utile se lit dans le top-1, le MRR et le regret. Le meilleur NLL tombe à une température de 3,0 alors que la valeur livrée est 1,0 : c'est la calibration qui doit trancher, pas ce tableau.

## Hors entraînement

Les 171 contextes du benchmark sont dans le corpus de distillation. Pour mesurer autre chose, 124 contextes ont été pris dans `rlvr-53`, `rlvr-real` et `rlvr-synth`, absents de `data/distill.jsonl`. La preuve de non-recouvrement est exacte : zéro identité commune avec les lignes distillées. Dix-neuf contextes restent proches après masquage de l'hôte, du port et du service.

| Jeu | Contextes | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,936 | 0,9999 | 0,587 | 0,120 | 66,7 % | 0,000056 |
| frais, hors entraînement | 124 | **0,81 %** | 0,135 | 0,153 | 6,522 | 0,657 | 0 % | 0,227 |

Le modèle ne généralise pas à ces contextes. Il ne répond jamais `STOP`, alors que 44 des 124 contextes ont `STOP` comme action optimale. Les états frais sont aussi plus larges : 14 candidats et environ 1 220 jetons de prompt, contre 3 à 5 candidats et 340 à 590 jetons dans le corpus d'entraînement.

Deux vérifications écartent une erreur de mesure. Le classement ne dépend pas du nombre de candidats : en limitant chaque ligne à 3 candidats, le top-1 frais reste à 6,0 %. Et un ajustement de température sur ce jeu frais, avec 86 contextes d'ajustement et 38 de validation, donne une température de 10,0, borne haute de la grille, avec un top-1 de 2,6 % sur la validation. Le modèle est donc à la fois faux et trop confiant sur ces états.

Le fichier livré `nseft/calibration.json` reste volontairement inchangé : `calibration_scope: none`, température 1.0, `calibrated: false`. Le rapport complet est dans `reports/calibration-fresh.json`.

Conséquence pratique : les probabilités affichées n'ont de sens que sur des états proches du laboratoire du corpus d'entraînement. Sur une cible ou un environnement inconnu, la recommandation n'est pas fiable.

!!! warning "Garde-fou"
    `phronesis suggest` signale chaque port dont l'état sort de la plage du corpus d'entraînement, soit plus de 5 candidats ou plus de 677 jetons de prompt. La sortie JSONL porte alors `"in_training_range": false` et un avertissement résume le nombre de ports concernés.

```powershell
python scripts\benchmark_suggestions.py --split test --generation
python scripts\measure_agreement.py

python scripts\build_fresh_contexts.py
python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --tag fresh
python scripts\calibrate_probabilities.py --rows reports\fresh-test.rows.jsonl --fresh --allow-calibrated --output reports\calibration-fresh.json
```

!!! warning "La calibration écrit `nseft/calibration.json` par défaut"
    `calibrate_probabilities.py` remplace le fichier livré si `--output` n'est pas précisé. Le fichier livré indique `calibration_scope: none` et une température de 1.0. Un ajustement in-sample change les probabilités affichées : gardez `--output` vers un fichier séparé tant que le jeu frais n'est pas validé.

Le jeu frais contient 124 contextes, 118 entrées uniques. Dix-neuf sont `near` : leur état devient identique à un état distillé après masquage de l'hôte, du port et du service. `--exclude-near` de `calibrate_probabilities.py` les retire pour un ajustement plus strict.

`benchmark_suggestions.py` écrit `reports/suggestions-<split>.json`, `.md`, `.csv` et les scores par contexte. `measure_agreement.py` compare le top-1 de la séquence au top-1 de la génération sur les mêmes prompts. `calibrate_probabilities.py` ajuste la température sur la validation et écrit `nseft/calibration.json`.

Les mesures sur les splits de `data/rlvr-full/prepared` restent **in-sample** : `rlvr-full2`, qui a servi à la distillation, porte ces mêmes contextes. Les contextes `rlvr-53`, `rlvr-real` et `rlvr-synth` sont absents de `data/distill.jsonl` et servent de jeu frais. `calibrated: true` exige une validation séparée sur ce jeu frais, pas un ajustement sur les mêmes lignes.
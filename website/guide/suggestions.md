# Suggestions, probabilités et templates

`phronesis suggest` classe plusieurs scripts par port au lieu d'en choisir un seul. Chaque candidat reçoit un score de séquence et une probabilité conditionnelle à la liste fournie.

## Utilisation

```powershell
phronesis suggest --xml examples\demo-scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 8
```

Options principales :

- `--max-candidates N` : nombre de scripts notés par port, 24 par défaut.
- `--all-candidates` : note tout le pool filtré au lieu de le plafonner.
- `--top-k N` : nombre de suggestions affichées.
- `--min-prob P` : masque les suggestions sous ce seuil.
- `--stop-threshold P` : décision STOP si sa probabilité dépasse ce seuil.
- `--all-scripts` : ajoute les scripts communautaires sûrs au pool.
- `--allow-risky` : autorise les scripts officiels intrusive, brute, dos, exploit, malware et fuzzer.
- `--allow-external` : autorise les scripts qui contactent un service tiers.
- `--templates DOSSIER` : charge des templates YAML.
- `--profile FICHIER` : charge un profil de valeurs par défaut.
- `--explain` : ajoute les raisons issues des templates. Sans template, rien ne s'ajoute.

## Honnêteté des probabilités

Le modèle a été distillé sur `rlvr-full2`, qui contient les splits validation et test du benchmark. Les probabilités affichées sur ces contextes sont donc **in-sample** et conditionnelles à la liste de candidats. Le fichier livré porte `calibration_scope: none` ; une portée `in_sample` apparait seulement après un ajustement, et `fresh_contexts` exige le jeu frais. Ne les lisez pas comme une fréquence validée de découverte.

La température de la softmax se règle avec `scripts/calibrate_probabilities.py`, par minimisation de la NLL. L'ajustement ne transforme pas le score en probabilité validée, et un jeu frais labellisé, prouvé absent de `data/distill.jsonl`, reste nécessaire pour écrire `calibrated: true`.

Le fichier `nseft/calibration.json` documente la température retenue, la portée et les limites. La version livrée n'a pas été ajustée : `temperature` vaut 1.0, `calibration_scope` vaut `none` et `calibrated` vaut `false`. Le meilleur NLL du split validation tombe autour de 3.0, mais aucun ajustement n'est publié tant que le jeu frais n'est pas mesuré.

Les scripts personnels sont notés en zero-shot. Leur score reflète la plausibilité de l'identifiant et de la description, pas une probabilité validée.

## Templates

Un template est un fichier YAML ou JSON, sans code. Il matche l'état Nmap et ajuste les candidats :

```yaml
schema: 1
id: http-any-port
when:
  service: [http, https, domain]
  product: ["*nginx*", "*apache*", "*httpd*"]
apply:
  scripts: ["http-*", "ssl-*"]
  add: ["http-title"]
  exclude: ["http-brute", "*-dos"]
  logit_boost: 0.7
  stop: false
```

- `when` : conditions AND; les listes sont des OR; globs insensibles à la casse.
- `scripts` : scripts déjà candidats à booster.
- `add` : ajoute un script du catalogue, seulement s'il est autorisé par les filtres de sécurité.
- `exclude` : retire des candidats; gagne sur les boosts.
- `logit_boost` : ajustement additif dans l'espace logit.
- `stop` : force STOP pour les ports qui matchent.

Exemples fournis : `templates/http-any-port.yaml`, `templates/wordpress.yaml`.

## Profils

Un profil YAML ou JSON fixe les défauts d'une session sans code :

```powershell
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Il peut régler les templates, le pool, `top_k`, `max_candidates`, `min_prob`, `stop_threshold`, le format, les chemins et le device. Les options passées explicitement sur la ligne de commande gagnent. Les chemins relatifs partent du dossier du profil. Un profil de plus de 64 Kio ou avec une clé inconnue est refusé.

## Scripts personnels

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
```

Un script personnel est auto-inclus s'il est documenté, classé sûr et placé dans un dossier dédié. Les scripts sans description ou sans catégories restent explicites. Les doublons d'identifiant officiels gagnent par défaut; `--personal-overrides` inverse la priorité.

## Mise à jour de la base

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online
phronesis update-db --rollback
```

`update-db` construit une bibliothèque de staging, vérifie les hashes et le catalogue, sauvegarde l'ancienne bibliothèque puis la remplace. Il ne touche ni au modèle, ni aux templates, ni aux scripts personnels. Aucun script n'est exécuté pendant la mise à jour. Le registre pinne le SHA-256 des archives et n'accède au réseau qu'avec `--online`. Les sources sans licence sont incluses avec avertissement; `--strict-license` les bloque. Voir [Bibliothèque NSE](bibliotheque-nse.md).

## Limites

- Une probabilité dépend de la liste fournie; ajouter un candidat change les valeurs.
- Le score est une somme de log-probabilités, sans normalisation par la longueur : un identifiant long peut être légèrement pénalisé.
- Sur CPU, le modèle tourne en float32. La notation coûte une médiane de 1,7 à 2,6 s par port sur le split test, avec 3 à 5 candidats, prompt compris, et environ 6,8 s avec 14 candidats. Le coût croît avec le nombre de candidats et la longueur du prompt.
- Un port avec plus de 14 candidats ou plus de 1 572 jetons de prompt sort de la plage d'entraînement. `suggest` le signale par un avertissement et par `"in_training_range": false` en JSONL. Hors entraînement, sur le jeu de contrôle, le top-1 strict tombe à 13,7 %.
- Les templates ne peuvent pas contourner les filtres de sécurité.
- `update-db` vérifie l'intégrité par hash et commit, pas l'authenticité d'une source compromise.
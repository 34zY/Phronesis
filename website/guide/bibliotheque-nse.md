# Bibliothèque NSE incluse

Phronesis fournit une bibliothèque NSE prête à l'emploi dans `nse-library/`. L'utilisateur n'a pas besoin de chercher des scripts ailleurs pour les usages courants.

## Contenu

- 619 scripts officiels Nmap 7.992 dans `scripts/`.
- Le `nselib` correspondant dans `nselib/`, nécessaire à la majorité des scripts.
- 30 ajouts communautaires uniques dans `community/`, dont hackertarget, vulners, psc4re et des scripts personnels.
- Les copies complètes des collections et les doublons dans `sources/`, pour la provenance. Ils ne sont pas chargés automatiquement.
- `catalog.jsonl`, `manifest.json`, `LICENSES/` et `THIRD_PARTY_NOTICES.md`.

## Pool automatique

Par défaut, le sélecteur ne propose que les scripts officiels dont les catégories touchent `safe`, `default`, `discovery`, `version`, `vuln`, `auth` ou `info`. Les scripts `intrusive`, `brute`, `exploit`, `dos`, `malware`, `fuzzer`, `external`, communautaires et personnels sont exclus.

Pour les utiliser :

- `--scripts identifiant` force un ou plusieurs scripts précis.
- `--allow-risky` autorise les scripts officiels intrusive, brute, dos, exploit, malware et fuzzer.
- `--all-scripts` ajoute les scripts communautaires sûrs au pool automatique.
- `--allow-external` autorise les scripts `external`, qui envoient des données à un tiers.
- Un script personnel documenté et sûr s'ajoute automatiquement dès que `--personal-dir` désigne son dossier. Sinon, `--scripts` le force explicitement.

Le modèle ne reçoit que l'identifiant et la description `@output` du script. Le pool de candidats détermine ce qu'il peut choisir.

## Test avec un script communautaire

Le test ci-dessous force un candidat communautaire sur un état WordPress. Comme il n'y a qu'une action possible, ce test vérifie le chemin complet et le rendu, pas la préférence du modèle. `http-wordpress-info` vient de la collection hackertarget.

```powershell
phronesis --xml examples/community-scan.xml --scripts http-wordpress-info --silent
```

![Sélection d'un script communautaire](../assets/phronesis-community.gif)

`--all-scripts` ajoute les scripts communautaires sûrs au pool automatique. Le modèle peut néanmoins préférer un script officiel, ou répondre `STOP`. Pour tester un script communautaire précis, `--scripts` est la voie explicite.

## Licences

Les scripts officiels Nmap sont sous Nmap Public Source License 0.95. Le texte est dans `LICENSES/nmap-NPSL.txt`.

Les collections communautaires conservent leurs licences. Les collections sans fichier LICENSE sont signalées `unlicensed` dans `THIRD_PARTY_NOTICES.md`. Leur redistribution n'est pas vérifiée. Vérifiez les notices avant de republier la bibliothèque.

## Vérifier la bibliothèque

```powershell
python tools/build_nse_library.py --check
```

La commande vérifie les empreintes SHA-256, le catalogue, les identifiants uniques et la cohérence de `script.db`. Aucun script n'est exécuté.

## Mettre à jour la bibliothèque

La construction se fait depuis les collections locales, sans réseau :

```powershell
python tools/build_nse_library.py --source D:\nse-scripts --dest nse-library --update
```

La commande réécrit `catalog.jsonl`, `manifest.json` et `data/nse-catalog.jsonl`. Elle refuse un commit officiel inattendu sans `--allow-commit-mismatch`.

## Utilisation avec Nmap

Le wrapper passe `NMAPDIR` au Nmap qui exécute le script. Il n'utilise pas `--datadir`, qui remplacerait aussi les fichiers de données de Nmap.

Sous Windows, Phronesis utilise le Nmap du PATH ; s'il passe par WSL, `NMAPDIR` est converti en chemin `/mnt/...`. Vérifiez alors que le dossier est lisible depuis WSL.

## Mise à jour de la bibliothèque

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --source-dir D:\nse-scripts
phronesis update-db --rollback
```

La commande construit une bibliothèque de staging, vérifie les hashes et le catalogue, sauvegarde l'ancienne version puis la remplace. Elle ne touche pas aux scripts personnels, aux templates ou au modèle. Aucun script n'est exécuté pendant la mise à jour.

Le registre `nseft-sources.json` ajoute des sources pinnées :

```powershell
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
phronesis update-db --registry nseft-sources.json --source all
```

- `--source all` reconstruit la bibliothèque à partir du registre : elle peut contenir un peu moins de scripts que l'installation actuelle. Le nombre exact s'affiche en fin de mise à jour.
- Une archive n'est acceptée que si son SHA-256 correspond à la valeur pinnée du registre.
- Aucun accès réseau sans `--online` explicite. `--archive` permet d'utiliser un fichier déjà téléchargé.
- Les sources sans licence sont incluses avec un avertissement et les notices habituelles; `--strict-license` les bloque. `--force` accepte en plus une archive dont le SHA-256 n'est pas pinné.
- Une signature Ed25519 déclarée est vérifiée si le module `cryptography` est installé. Sinon l'update refuse de continuer. Le registre livré ne déclare aucune signature : l'intégrité repose sur le SHA-256 pinné, pas sur l'authenticité de la source.
- `--dry-run` construit et vérifie dans un dossier temporaire, sans écrire dans la bibliothèque.
- `--rollback` restaure la dernière sauvegarde.

## Scripts personnels

Un dossier personnel dédié peut être indexé avec `phronesis index --personal DIR --output FILE`, puis utilisé avec `phronesis suggest --personal-dir DIR`. Les scripts documentés et sûrs sont auto-inclus; les autres restent explicites. Voir [Suggestions et templates](suggestions.md).

## Sécurité

Les scripts NSE sont du code Lua exécutable. Le pool par défaut les limite aux scripts officiels non risqués, mais `--scripts`, `--allow-risky` et `--run` restent des actions explicites. Vérifiez toujours la commande et le périmètre avant une exécution.
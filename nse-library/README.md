# Bibliothèque NSE incluse

Scripts officiels Nmap 7.992 et collections locales, prêts pour `NMAPDIR`.

- `scripts/` : scripts officiels uniques, chargeables par identifiant.
- `nselib/` : modules officiels 7.992 et ajouts cldrn uniques.
- `community/` : ajouts uniques des collections, jamais choisis automatiquement.
- `sources/` : copies complètes des collections et doublons, pour la provenance.
- `catalog.jsonl` : catalogue utilisé par `phronesis` et `nmap_select.py`.
- `manifest.json` : empreintes SHA-256 et provenance.

Le pool par défaut de `phronesis` ne contient que les scripts officiels `safe`, `default`, `discovery` et `version`.
Les scripts community, `external`, `intrusive`, `brute`, `exploit`, `dos` et personnels demandent `--scripts` ou `--allow-risky`.

Vérification : `python tools/build_nse_library.py --check`.

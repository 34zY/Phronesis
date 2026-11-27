# Démonstrations

## Rejouer un scan hors ligne

Fournissez un XML connu et observez la proposition. Cette démonstration est reproductible et n'envoie aucun trafic réseau.

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Le fichier `examples/quickstart-scan.xml` utilise une adresse réservée à la documentation.

## Tester un script personnel

Ajoutez un script NSE documenté dans `NSE_PERSONAL`, puis forcez-le comme candidat :

```powershell
phronesis --xml scan.xml --scripts mon-script,http-title
```

Le modèle reçoit la description du script. Vérifiez qu'il choisit un candidat pertinent, ou `STOP` si le script n'apporte rien dans cet état.

## Scanner un laboratoire

```powershell
phronesis 192.0.2.10 -p 80,443
```

Remplacez l'adresse par une cible de laboratoire autorisée. Ajoutez `--run` seulement si vous voulez exécuter le script proposé.

## À garder en tête

- Le modèle propose, Nmap exécute.
- Une proposition peut être fausse ou peu utile. Une réponse `STOP` est aussi un résultat normal.
- La cible et chaque script exécuté doivent appartenir au périmètre autorisé.
- Le benchmark est réalisé sur un laboratoire contrôlé. Il ne garantit pas le même résultat sur une cible réelle.
# Comment ça marche

## Le parcours d'une décision

1. Le wrapper lit un XML Nmap existant, ou lance une reconnaissance de base si une cible est fournie.
2. Il extrait les ports ouverts, les services reconnus, les résultats déjà collectés et les scripts candidats de `nse-library/`.
3. Il envoie au modèle l'état connu et la liste des candidats.
4. Il vérifie que la réponse est un identifiant présent dans la liste, ou `STOP`.
5. Il affiche la commande Nmap correspondante. Il ne l'exécute que si `--run` est présent.

Le modèle choisit une action parmi les candidats. Il ne choisit pas la cible, l'autorisation ou le niveau de risque. Il rend **une décision par port**, pas un classement de toute la bibliothèque. La liste complète des scripts est disponible avec `phronesis --catalog`.

## Entrées du modèle

Le message contient trois éléments :

- `state` : l'hôte, le port, le service, les faits connus et les faits incertains.
- `candidates` : les scripts proposés, avec leur identifiant et leur description.
- `stop` : l'action spéciale à choisir quand aucune action ne vaut le coût.

La réponse attendue est un objet JSON unique, par exemple `{"action":"ssl-cert"}` ou `{"action":"STOP"}`.

## Rôle du wrapper

`nmap_select.py` prépare les candidats, appelle le modèle, valide la réponse et construit la commande Nmap. Il conserve la décision d'exécution, le périmètre et les garde-fous de cible et d'identifiant.

Le modèle ne lance aucun scan et ne dispose d'aucun accès réseau.
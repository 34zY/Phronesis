# Sécurité et périmètre

## Exécution réseau

Le comportement par défaut affiche des suggestions. Une cible fournie sans XML déclenche tout de même un scan de base `-sV`. `--run` lance en plus les scripts recommandés. Ces scripts peuvent communiquer avec la cible et produire des effets propres à leur implémentation.

N'utilisez le projet que sur des systèmes et des plages explicitement autorisés. Inspectez le script NSE, ses arguments et la commande finale avant toute exécution active.

## Entrées et confiance

- Les identifiants NSE forcés et les cibles sont validés avant l'usage dans une commande.
- Les imports XML sont limités en taille et refusent les déclarations d'entité.
- Les fichiers `.nse` sont lus comme du texte. Le catalogue ne certifie pas leur innocuité.
- Les descriptions de scripts sont des données non fiables. N'y placez pas de secrets.
- Les sorties du modèle peuvent être erronées. Elles ne sont pas une autorisation d'exécution.

## Templates et scripts personnels

Les templates sont des fichiers de données, sans code. Ils ne peuvent pas ajouter un script que les filtres de sécurité refusent.

Les scripts personnels sont du code Lua non relu. Ils sont marqués `personal` et `unreviewed`, hashés avant exécution et auto-inclus seulement s'ils sont documentés et sûrs.

`phronesis update-db` ne lance aucun script. Il vérifie les hashes, sauvegarde l'ancienne bibliothèque et peut rollback. Une source compromise reste possible : le registre pinné protège l'intégrité, pas l'authenticité.

## Confidentialité

L'analyse d'un XML, la préparation des candidats et l'inférence se font en local. Aucun script personnel n'est envoyé à un service distant.

Les journaux et les artefacts peuvent contenir des résultats de scan sensibles. Vérifiez leur contenu avant de les partager.
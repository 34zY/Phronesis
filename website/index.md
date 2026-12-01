<div class="ph-banner" markdown="1">

![Phronesis, sélecteur de scripts NSE pour Nmap](assets/phronesis-banner.webp)


<img src="assets/explainer-fr.svg" alt="Animation pas à pas : un état de scan entre, Phronesis classe les scripts NSE pour chaque port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**Le sélecteur de scripts Nmap NSE qui tient compte de ce que le scan sait déjà.**

Phronesis reçoit l'état d'un scan, avec les ports ouverts, les services reconnus et les résultats déjà collectés, puis une liste de scripts candidats. Il renvoie un seul identifiant de script, ou `STOP` si aucun ne vaut son coût. Le wrapper affiche la commande Nmap correspondante sans l'exécuter.

[:fontawesome-brands-github: Dépôt GitHub Phronesis](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Fiche du modèle](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Décision hors ligne](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Plateformes](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">Résultats in-sample</span>

![Phronesis classant jusqu'à 4 scripts NSE par port, avec probabilités et STOP](assets/phronesis-suggest.gif)

## Démarrage en une commande

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Cette commande analyse un XML de démonstration sans envoyer de trafic réseau. Elle affiche le script choisi et la commande Nmap correspondante, sans l'exécuter. Si l'installation n'est pas faite, commencez par [l'installation](installation.md), puis suivez le [démarrage rapide](quickstart.md).

## Ce que fait le projet

- Analyse un XML Nmap existant et choisit un script par port, ou `STOP`.
- Lit le XML sur l'entrée standard, donc `nmap ... -oX - cible | phronesis` fonctionne.
- Peut lancer une reconnaissance `-sV` sur une cible autorisée avant de proposer un script.
- N'exécute un script que si `--run` est ajouté explicitement.
- Embarque une bibliothèque NSE prête à l'emploi, avec un pool automatique limité aux scripts officiels non risqués.
- Tourne en local, sur CPU, sans appel réseau pour la décision.

## Résultats mesurés

Sur 171 contextes de laboratoire. Les deux méthodes à base de modèle utilisent le même prompt et les mêmes paramètres ; les autres lignes sont des repères :

| Méthode | Accord avec l'action optimale | Accord hors STOP | Regret moyen | STOP | Sorties invalides |
|---|---:|---:|---:|---:|---:|
| STOP systématique | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Règle simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, classement (top 1)** | **87,1 %** | non mesuré | **0,000081** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0, JSON strict | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, schéma JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oracle (plafond) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Le GGUF avec schéma JSON trouve l'action optimale dans 94,2 % des 171 contextes ; sans schéma, 8,2 % de ses réponses sont invalides. La ligne Safetensors est le chemin de classement (`suggest`), mesuré sans passer par la génération.

!!! warning "Résultat in-sample, et échec hors entraînement"
    Ces 171 contextes ont servi à entraîner le teacher. Sur 124 contextes hors corpus, le top-1 strict tombe à 13,7 %, `STOP` est juste sur 7 contextes sur 44 qui n'exigent aucun script, et ces 124 contextes ont aussi servi à choisir cette version. Le tableau décrit donc surtout des situations déjà vues. Le détail et les limites sont dans le [benchmark](benchmark.md).

## Limites à connaître

- Une recommandation ne valide ni la cible ni le périmètre d'intervention.
- Le benchmark est réalisé sur un laboratoire contrôlé, pas sur des missions clients.
- `--run` exécute réellement les scripts proposés. Vérifiez la commande, le script et la cible avant de l'utiliser.
- Les scripts NSE personnels sont du code exécutable fourni par l'utilisateur.

## Par où continuer

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### Installer

Python 3.10 minimum, PyTorch, puis l'environnement et les dépendances. Le modèle est fourni avec le dépôt, pas avec le paquet pip.

[Installation](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### Essayer

Un XML de démonstration, aucun trafic réseau. Première décision en une commande.

[Démarrer](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### Comprendre

Classement des candidats, probabilités conditionnelles, benchmarks et limites.

[Suggestions](guide/suggestions.md){ .md-button }

</div>

</div>

| Page | Pour quoi |
|---|---|
| [Utilisation](guide/utilisation.md) | Options, formats de sortie, pipes, codes de sortie |
| [MCP et skill Claude](mcp.md) | Connecteur Claude, skill, limites et dépannage |
| [Bibliothèque NSE](guide/bibliotheque-nse.md) | Scripts livrés, scripts persos, mises à jour |
| [Le modèle](modele.md) | Format d'entrée, sortie attendue, llama.cpp |
| [Benchmark](benchmark.md) | Chiffres, protocole, limites |
| [Sécurité](guide/securite.md) | Périmètre, exécution, données |
| [Déploiement](guide/deploiement.md) | Installation sur une autre machine, air-gapped |
| [Démonstrations](guide/showcase.md) | Exemples réels et GIF |
| [Licence et liens](guide/references.md) | Licence, sources, contact |

## Soutenir le projet

Le projet est libre et sans compte à créer. Une étoile, un like ou un retour d'usage suffisent déjà.

[:fontawesome-brands-github: Étoile sur GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Liker la fiche modèle](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: Sponsoriser sur GitHub](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: Offrir un café](https://buymeacoffee.com/34zy){ .md-button }

Mettez une étoile sur GitHub, un like sur la fiche Hugging Face, offrez un café ou sponsorisez : tout aide, et les retours d'usage encore plus.


## Auteur

Projet et modèle par **34zY**. Retrouvez le suivi sur [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis) et la fiche modèle sur [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).
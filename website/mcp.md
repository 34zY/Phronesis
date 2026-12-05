# MCP et skill Claude

MCP (Model Context Protocol) est un protocole qui permet à un client d’IA d’appeler les outils fournis par un autre programme. Ce serveur local stdio permet à Claude de demander à Phronesis de classer des scripts NSE à partir d’un XML Nmap existant. Il renvoie des suggestions et une commande imprimée, sans lancer Nmap ni envoyer de trafic de scan.

Outil unique : `suggest_scripts(xml, top_k=5, personal_dir=None)` ; `xml` contient le texte XML, pas un chemin de fichier.

## Installation et test rapide

Depuis la racine du dépôt, utilisez un environnement Python qui fait déjà fonctionner Phronesis ; voir [Installation](installation.md). Installez `mcp` dans ce même environnement, puis vérifiez le serveur :

```bash
python -m pip install mcp
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

Lancez manuellement le serveur stdio :

```bash
python integrations/mcp/phronesis_mcp.py
```

L’attente d’un client sur stdin est normale ; arrêtez ce test manuel avec Ctrl+C avant de connecter Claude. Le client démarre son propre processus serveur.

## Connecter Claude

### Claude Code : `.mcp.json` du projet

Placez ce fichier à la racine du dépôt et démarrez Claude Code depuis ce dossier. `python` doit désigner l’environnement contenant `mcp`. Claude Code développe la variable d’environnement ; la valeur vide de repli permet l’usage sans scripts personnels, et tout `personal_dir` fourni est alors refusé.

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "python",
      "args": [
        "integrations/mcp/phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "${PHRONESIS_PERSONAL_ROOT:-}",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

### Claude Code : ligne de commande

Alternative à l’édition de `.mcp.json`, vérifiée avec `claude mcp add --help` dans Claude Code 2.1.333. Cette commande écrit la configuration du projet ; lancez-la uniquement pour enregistrer le connecteur. Si `PHRONESIS_PERSONAL_ROOT` est définie avant de démarrer Claude, le serveur en hérite.

```bash
claude mcp add --transport stdio --scope project phronesis --env PHRONESIS_DEVICE=cpu -- python integrations/mcp/phronesis_mcp.py
```

### Claude Desktop

Ouvrez Settings > Developer > Edit Config. Sous Windows, le fichier est `%APPDATA%\Claude\claude_desktop_config.json` ; sous macOS, `~/Library/Application Support/Claude/claude_desktop_config.json`. Fusionnez cette entrée dans `mcpServers`, remplacez tous les chemins fictifs, puis redémarrez complètement Desktop. L’interpréteur doit contenir `mcp` ; `PHRONESIS_PERSONAL_ROOT` doit être un dossier parent existant des dossiers de scripts personnels.

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "C:\\CHEMIN\\VERS\\python.exe",
      "args": [
        "C:\\CHEMIN\\VERS\\phronesis-nmap-selector\\dev\\integrations\\mcp\\phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "C:\\CHEMIN\\VERS\\nse-personnels",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

## Installer le skill

Copiez le dossier entier `integrations/claude/phronesis/` vers `~/.claude/skills/phronesis/` pour tous vos projets Claude Code, ou vers `.claude/skills/phronesis/` à la racine d’un projet pour ce projet. Le fichier final doit être `SKILL.md` dans ce dossier. Ces emplacements concernent Claude Code ; le chargement du skill dans Desktop est non testé sur cette version.

Le skill exige un accord explicite pour chaque commande Nmap proposée avant son exécution. Installer le connecteur n’installe pas le skill.

## Exemple

Avec les deux scripts de démonstration de `tests/test_mcp_suggest.py` installés dans `my-nse` sous la racine configurée, demandez :

```text
Lis examples/quickstart-scan.xml et transmets son contenu XML à suggest_scripts avec top_k=6 et personal_dir="my-nse". Affiche le classement, les sources et la commande exacte renvoyée. Ne lance pas Nmap.
```

Référence CPU attendue pour 443/tcp HTTPS, probabilités arrondies à trois décimales :

| Script | Probabilité | Source |
|---|---|---|
| `http-title` | 0.291 | `official` |
| `http-server-header` | 0.198 | `official` |
| `http-methods` | 0.182 | `official` |
| `http-internal-admin-panel` | 0.157 | `personal` |
| `http-robots.txt` | 0.066 | `official` |
| `http-aspnet-debug` | 0.051 | `official` |

Proposition imprimée, pas une instruction d’exécution :

```text
nmap -Pn -sV -p 443 --script http-title 192.0.2.10
```

Claude doit préciser que rien n’a été exécuté. Les probabilités comparent les candidats ; elles ne sont pas une confiance calibrée. Les valeurs GPU peuvent légèrement différer. `my-nse` est une configuration de démonstration, pas un dossier livré à la racine du dépôt ; omettez `personal_dir` si vous n’avez pas de scripts personnels.

## Périmètre et configuration

- Limite XML : 2 Mio (2 097 152 octets UTF-8) ; timeout du sous-processus : 120 s.
- `top_k` : entier de 1 à 14, défaut 5 ; plafond de candidats : 14 par port.
- L’outil renvoie `results`, avec hôte, port, protocole, service, classement et commande ; `command` peut valoir `null` lorsque le CLI ne propose aucune commande.
- Il ne scanne pas, n’exécute pas de NSE, n’accepte pas un chemin de fichier XML et ne lit pas les scripts personnels hors de la racine configurée.

| Variable | Rôle / défaut |
|---|---|
| `PHRONESIS_PERSONAL_ROOT` | Racine autorisée pour `personal_dir` ; non définie, elle entraîne un refus. Les chemins personnels relatifs sont résolus sous cette racine ; les chemins résolus hors de celle-ci sont refusés. |
| `PHRONESIS_CLI` | Exécutable CLI ou chemin `.py` ; défaut : `nmap_select.py` du dépôt. |
| `PHRONESIS_PYTHON` | Seulement pour un CLI `.py` : `.venv-grpo/Scripts/python.exe` du dépôt si ce chemin Windows existe, sinon l’interpréteur du serveur. |
| `PHRONESIS_DEVICE` | Transmise à `--device` ; non définie, elle laisse le choix au CLI. Utilisez `cpu` pour comparer à la référence. |

Note sur le code : le commentaire d’en-tête du serveur annonce l’interpréteur courant par défaut ; `_cli_command()` préfère en réalité le venv du dépôt comme indiqué ci-dessus.

## Dépannage

- `ModuleNotFoundError: mcp` : installez `mcp` avec l’interpréteur utilisé par le connecteur ; un second interpréteur Phronesis peut être choisi avec `PHRONESIS_PYTHON`.
- `personal_dir` refusé : vérifiez la variable racine du serveur, l’existence du dossier et son emplacement résolu ; ne tentez pas un autre chemin extérieur pour contourner le refus.
- Différences CPU/GPU : fixez `PHRONESIS_DEVICE=cpu` et vérifiez `PHRONESIS_PYTHON` avant de comparer les scores.
- Le serveur ne démarre pas : vérifiez Python, le chemin du script, le JSON et les journaux du client ; lancez-le manuellement avec le même interpréteur. L’attente silencieuse sur stdin n’est pas un échec de démarrage.

## Vérification et sources

Vérifié localement : Python 3.11.9, `mcp` 2.3.0, initialisation stdio et découverte de l’outil unique, compilation et 7 tests réussis. La syntaxe d’enregistrement Claude Code a été vérifiée avec `--help` ; aucun connecteur n’a été enregistré. La commande d’installation a été vérifiée avec `--help`, `mcp` étant déjà installé.

Connexion Claude Desktop et chargement du skill, MCP 1.x, installation des dépendances sur un environnement neuf et sortie GPU : non testés sur cette version.

Sources : `integrations/mcp/phronesis_mcp.py`, `integrations/claude/phronesis/SKILL.md`, `tests/test_mcp_suggest.py` ; instructions officielles des clients :

- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Desktop MCP](https://modelcontextprotocol.io/docs/develop/connect-local-servers)

# MCP und Claude-Skill

MCP (Model Context Protocol) ist ein Protokoll, mit dem ein KI-Client Werkzeuge eines anderen Programms aufrufen kann. Über diesen lokalen stdio-Server lässt Claude NSE-Skripte aus vorhandenen Nmap-XML-Daten von Phronesis ordnen. Der Server liefert Vorschläge und einen angezeigten Befehl, ohne Nmap zu starten oder Scan-Verkehr zu erzeugen.

Einziges Werkzeug: `suggest_scripts(xml, top_k=5, personal_dir=None)`; `xml` ist der XML-Text, kein Dateipfad.

## Installation und Schnelltest

Im Repository-Stamm ein Python-Umfeld verwenden, in dem Phronesis bereits funktioniert; siehe [Installation](installation.md). `mcp` dort installieren und den Server prüfen:

```bash
python -m pip install mcp
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

Den stdio-Server manuell starten:

```bash
python integrations/mcp/phronesis_mcp.py
```

Das Warten auf einen Client über stdin ist normal; diesen manuellen Test vor der Verbindung mit Claude mit Strg+C beenden. Der Client startet einen eigenen Serverprozess.

## Claude verbinden

### Claude Code: Projektdatei `.mcp.json`

Diese Datei im Repository-Stamm ablegen und Claude Code dort starten. `python` muss auf das Umfeld mit `mcp` verweisen. Claude Code ersetzt die Umgebungsvariable; der leere Ersatzwert erlaubt die Nutzung ohne eigene Skripte, wobei ein übergebenes `personal_dir` abgelehnt wird.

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

### Claude Code: Kommandozeile

Alternative zur Bearbeitung von `.mcp.json`, anhand von `claude mcp add --help` in Claude Code 2.1.333 geprüft. Der Befehl schreibt die Projektkonfiguration; nur zur gewünschten Registrierung ausführen. Eine vor dem Claude-Start gesetzte Variable `PHRONESIS_PERSONAL_ROOT` wird an den Server vererbt.

```bash
claude mcp add --transport stdio --scope project phronesis --env PHRONESIS_DEVICE=cpu -- python integrations/mcp/phronesis_mcp.py
```

### Claude Desktop

Settings > Developer > Edit Config öffnen. Unter Windows liegt die Datei in `%APPDATA%\Claude\claude_desktop_config.json`, unter macOS in `~/Library/Application Support/Claude/claude_desktop_config.json`. Diesen Eintrag mit `mcpServers` zusammenführen, alle Platzhalterpfade ersetzen und Desktop vollständig neu starten. Der Interpreter braucht `mcp`; `PHRONESIS_PERSONAL_ROOT` muss ein vorhandenes Elternverzeichnis der eigenen Skriptordner sein.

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

## Skill installieren

Den ganzen Ordner `integrations/claude/phronesis/` nach `~/.claude/skills/phronesis/` für alle Claude-Code-Projekte oder nach `.claude/skills/phronesis/` im Projektstamm für dieses Projekt kopieren. Darin muss die Datei `SKILL.md` liegen. Diese Pfade gelten für Claude Code; das Laden des Skills in Desktop wurde mit dieser Version nicht getestet.

Der Skill verlangt vor der Ausführung jedes vorgeschlagenen Nmap-Befehls eine ausdrückliche Zustimmung. Die Installation des Connectors installiert nicht den Skill.

## Beispiel

Wenn die beiden Demo-Skripte aus `tests/test_mcp_suggest.py` unterhalb der konfigurierten Wurzel in `my-nse` installiert sind, fragen:

```text
Lies examples/quickstart-scan.xml und übergib den XML-Inhalt an suggest_scripts mit top_k=6 und personal_dir="my-nse". Zeige Ranking, Quellen und den exakt zurückgegebenen Befehl. Führe Nmap nicht aus.
```

Erwartete CPU-Referenz für 443/tcp HTTPS, Wahrscheinlichkeiten auf drei Dezimalstellen gerundet:

| Skript | Wahrscheinlichkeit | Quelle |
|---|---|---|
| `http-title` | 0.291 | `official` |
| `http-server-header` | 0.198 | `official` |
| `http-methods` | 0.182 | `official` |
| `http-internal-admin-panel` | 0.157 | `personal` |
| `http-robots.txt` | 0.066 | `official` |
| `http-aspnet-debug` | 0.051 | `official` |

Angezeigter Vorschlag, keine Ausführungsanweisung:

```text
nmap -Pn -sV -p 443 --script http-title 192.0.2.10
```

Claude muss sagen, dass nichts ausgeführt wurde. Die Wahrscheinlichkeiten vergleichen Kandidaten und sind keine kalibrierte Konfidenz. GPU-Werte können leicht abweichen. `my-nse` ist ein Demo-Aufbau und kein mitgelieferter Ordner im Repository-Stamm; ohne eigene Skripte `personal_dir` weglassen.

## Umfang und Konfiguration

- XML-Grenze: 2 MiB (2.097.152 UTF-8-Bytes); Timeout des Unterprozesses: 120 s.
- `top_k`: ganze Zahl von 1 bis 14, Standard 5; höchstens 14 Kandidaten je Port.
- Das Werkzeug liefert `results` mit Host, Port, Protokoll, Dienst, Ranking und Befehl; `command` kann `null` sein, wenn der CLI keinen Befehl vorschlägt.
- Es scannt nicht, führt keine NSE-Skripte aus, nimmt keinen XML-Dateipfad an und liest eigene Skripte nicht außerhalb der konfigurierten Wurzel.

| Variable | Zweck / Standard |
|---|---|
| `PHRONESIS_PERSONAL_ROOT` | Erlaubte Wurzel für `personal_dir`; ohne Wert wird es abgelehnt. Relative persönliche Pfade werden darunter aufgelöst; aufgelöste Pfade außerhalb werden abgelehnt. |
| `PHRONESIS_CLI` | CLI-Programm oder `.py`-Pfad; Standard: `nmap_select.py` des Repositorys. |
| `PHRONESIS_PYTHON` | Nur bei einer `.py`-CLI: `.venv-grpo/Scripts/python.exe` des Repositorys, falls dieser Windows-Pfad existiert, sonst der Server-Interpreter. |
| `PHRONESIS_DEVICE` | Wird an `--device` übergeben; ohne Wert entscheidet die CLI. Für den Referenzvergleich `cpu` setzen. |

Code-Hinweis: Der einleitende Serverkommentar nennt den aktuellen Interpreter als Standard; `_cli_command()` bevorzugt tatsächlich das Repository-venv wie oben beschrieben.

## Fehlersuche

- `ModuleNotFoundError: mcp`: `mcp` mit dem Interpreter des Connectors installieren; `PHRONESIS_PYTHON` kann einen zweiten Phronesis-Interpreter wählen.
- `personal_dir` abgelehnt: Wurzelvariable des Servers, Existenz und aufgelösten Ort prüfen; die Ablehnung nicht durch andere Pfade außerhalb umgehen.
- CPU/GPU-Abweichungen: `PHRONESIS_DEVICE=cpu` setzen und vor dem Vergleich `PHRONESIS_PYTHON` prüfen.
- Server startet nicht: Python, Skriptpfad, JSON und Client-Protokolle prüfen; manuell mit demselben Interpreter starten. Stilles Warten auf stdin ist kein Startfehler.

## Prüfung und Quellen

Lokal geprüft: Python 3.11.9, `mcp` 2.3.0, stdio-Initialisierung und Erkennung des einzigen Werkzeugs, Kompilierung und 7 erfolgreiche Tests. Die Registrierungssyntax für Claude Code wurde mit `--help` geprüft; es wurde kein Connector registriert. Der Installationsbefehl wurde mit `--help` geprüft, da `mcp` bereits installiert war.

Claude-Desktop-Verbindung und Laden des Skills, MCP 1.x, Installation in einem neuen Umfeld und GPU-Ausgabe: mit dieser Version nicht getestet.

Quellen: `integrations/mcp/phronesis_mcp.py`, `integrations/claude/phronesis/SKILL.md`, `tests/test_mcp_suggest.py`; offizielle Client-Anleitungen:

- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Desktop MCP](https://modelcontextprotocol.io/docs/develop/connect-local-servers)

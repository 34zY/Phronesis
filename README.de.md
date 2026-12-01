<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="website/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**Das nächste Nmap-NSE-Skript, das sich wirklich lohnt**

![Lizenz Apache 2.0](https://img.shields.io/badge/Lizenz-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Offline-Entscheidung](https://img.shields.io/badge/Entscheidung-offline-8E1C5B)
![Plattformen](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · **Deutsch** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Modellkarte auf Hugging Face](https://huggingface.co/34zY/Phronesis) · [Benutzerdokumentation](https://phronesis.34zy.red/de/)

<img src="website/assets/phronesis-suggest.gif" alt="Phronesis bewertet NSE-Skripte für jeden Port" width="720">

</div>

**Phronesis wertet aus, was dein Scan bereits gefunden hat, und schlägt das nächste sinnvolle NSE-Skript vor. Lohnt sich kein weiterer Lärm mehr, antwortet es mit `STOP`.**

Du übergibst den Zustand des Scans (offene Ports, erkannte Dienste, bisherige Ausgaben) und eine Liste möglicher Skripte. Zurück kommt genau eine Skript-ID oder `STOP`. Der Wrapper zeigt dann den passenden Nmap-Befehl an, führt ihn aber nicht aus.

## Projekt unterstützen

Ein Stern, ein Like oder eine kurze Rückmeldung zu deinem Einsatz hilft schon sehr.

- ⭐ Stern auf GitHub: [github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ Like für die Modellkarte: [34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors: [github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ Einen Kaffee spendieren: [buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## Systemanforderungen

| Ressource | Minimum | Empfohlen |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64 Bit, 4 Kerne | 8 Kerne oder mehr |
| RAM | 6 GB (2 GB mit dem GGUF) | 8 GB |
| Festplatte | 3 GB | 4 GB mit dem GGUF |
| GPU | keine | optional |

Gemessen auf einer CPU mit 8 Kernen: 2,3 GB RAM nach dem Laden des Modells, 3,2 GB in der Spitze, im Median 1,7 bis 2,6 s pro Port (3 bis 5 Kandidaten). Mehr dazu unter [Installation](https://phronesis.34zy.red/de/installation/#mindestkonfiguration).

## Quickstart

On Linux, install the CPU build of PyTorch first. The default Linux wheel pulls several GB of CUDA libraries:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

On Windows and macOS, `python -m pip install phronesis-nse` is enough.

```bash
phronesis doctor                      # checks Python, PyTorch, weights, Nmap and the NSE library
phronesis --xml scan.xml --top 8      # any Nmap XML, e.g. from: nmap -oX scan.xml -sV <target>
```

The first run downloads the model weights (about 1 GB) from Hugging Face, checks their SHA-256 and keeps them in your user cache: `%LOCALAPPDATA%\phronesis\model` on Windows, `~/.cache/phronesis/model` elsewhere. Set `PHRONESIS_MODEL_DIR` to use a folder you already have. `phronesis doctor` never downloads anything.

Once the weights are cached, Phronesis sends no traffic and runs nothing by itself. It prints the Nmap command for the script it picks. Nmap is only needed for live scans:

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, or Nmap inside WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## Direkt hinter Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

Mit `-oX -` schreibt Nmap sein XML auf die Standardausgabe. Du bekommst eine Zeile pro Port. `--format jsonl` liefert ein JSON-Objekt pro Entscheidung, `--commands` nur die Nmap-Befehle.

## Mitgelieferte NSE-Bibliothek

`nse-library/` enthält 649 Skripte samt der benötigten `nselib`: die 619 offiziellen Skripte aus Nmap 7.992 und dokumentierte Ergänzungen aus der Community. Phronesis nutzt standardmäßig diese Bibliothek und sucht nirgendwo sonst nach Skripten.

Der automatische Pool umfasst offizielle Skripte aus den Kategorien `safe`, `default`, `discovery`, `version`, `vuln`, `auth` und `info`, außer solchen, die zugleich riskant (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) oder `external` sind. Riskante offizielle Skripte erfordern `--allow-risky`, Community-Skripte `--all-scripts` und `external`-Skripte `--allow-external`. Dokumentierte, sichere eigene Skripte werden automatisch aufgenommen, sobald `--personal-dir` auf ihren Ordner zeigt; mit `--scripts` erzwingst du jede angegebene ID. Siehe [NSE-Bibliothek](https://phronesis.34zy.red/de/guide/bibliotheque-nse/).

## Was das Tool macht

- Liest eine vorhandene Nmap-XML-Datei und wählt pro Port ein Skript oder `STOP`.
- Nimmt XML über die Standardeingabe an, `nmap ... -oX - ziel | phronesis` funktioniert also direkt.
- Kann selbst einen `-sV`-Scan gegen ein freigegebenes Ziel starten und danach ein Skript vorschlagen.
- Führt ein Skript nur aus, wenn du `--run` angibst.
- Listet die gesamte Bibliothek mit `phronesis --catalog`.
- Läuft lokal auf der CPU. Das Modell ist rund 988 MB groß als Safetensors oder 506 MB als Q8_0-GGUF.

## Ergebnisse

171 Laborkontexte, die der Teacher im Training gesehen hat (in-sample), für jede Zeile derselbe Prompt und dieselben Einstellungen:

| Methode | Trifft die beste Aktion | Treffer ohne STOP | Mittlerer Regret | STOP | Ungültige Ausgaben |
|---|---:|---:|---:|---:|---:|
| Immer STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Einfache Regel | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, Ranking (Top 1)** | **87,1 %** | nicht gemessen | **0,000081** | 66,7 % | 0 % |
| Phronesis GGUF Q8_0, striktes JSON | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, JSON-Schema | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Orakel (Obergrenze) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Für das GGUF ist das JSON-Schema die richtige Einstellung: Es beseitigt die ungültigen Ausgaben. Bei 124 Kontexten, die das Modell im Training nie gesehen hat, setzt das Ranking das streng optimale Skript in 13,7 % der Fälle auf Platz 1, und ein nützliches Skript (Belohnung über 0,01 des Maximums) liegt bei 76 % der 80 Kontexte mit einem solchen Skript unter den ersten drei. `STOP` trifft in 7 von 44 Kontexten, in denen sich nichts lohnt: Genau das ist die Schwachstelle. Diese 124 Kontexte dienten auch zur Auswahl dieser Version, also sind sie eine Kontrolle, keine Validierung. Alle Details stehen im [Benchmark](https://phronesis.34zy.red/de/benchmark/).

## Verwendung

Eine vorhandene XML-Datei auswerten:

```bash
phronesis --xml pfad/zum/scan.xml --top 8
```

Ein Ziel scannen, für das du eine Freigabe hast:

```bash
phronesis 10.10.10.5 -p 80,443
```

Unter Windows verwendet Phronesis das Nmap aus dem `PATH` und weicht notfalls auf WSL aus. Gib `--run` nur an, wenn das vorgeschlagene Skript wirklich laufen soll. Alle Optionen und Ausgabeformate stehen im [Benutzerhandbuch](https://phronesis.34zy.red/de/guide/utilisation/).

## Sortierte Vorschläge

`phronesis suggest` sortiert pro Port mehrere Skripte und zeigt für jedes eine Wahrscheinlichkeit an, auch für eigene Skripte.

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Diese Wahrscheinlichkeiten gelten nur für Zustände, die dem Trainingslabor ähneln, und sie sind nicht kalibriert. Hat ein Port mehr Kandidaten oder einen längeren Prompt als alles im Training, gibt `suggest` eine Warnung aus. Mit YAML-Templates kannst du Skripte je nach Dienst, Produkt, Port oder Befund bevorzugen, ausschließen oder ergänzen. Siehe [Vorschläge und Templates](https://phronesis.34zy.red/de/guide/suggestions/).

## Eigene Skripte und Updates

```bash
phronesis index --personal ./meine-skripte --output ./meine-skripte/catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir ./meine-skripte
phronesis update-db --check
phronesis update-db --source-dir ./nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

Dokumentierte und sichere eigene Skripte werden automatisch aus ihrem Ordner übernommen. `update-db` baut die Bibliothek in einem separaten Bereich neu auf, prüft jeden Hash, sichert die vorherige Version und kann ein Rollback durchführen.

## Modellformate

- Safetensors, rund 988 MB, genutzt von `phronesis` und `nmap_select.py`.
- Q8_0-GGUF, rund 506 MB, für `llama.cpp` mit `--jinja`.

Ohne Grammatik schreibt das GGUF manchmal eine ungültige Antwort (8,2 % der Testkontexte). Ein `json_schema`, das `action` auf die Kandidaten-IDs und `STOP` beschränkt, senkt die ungültigen Ausgaben auf 0 % und hebt die Übereinstimmung im Test auf 94,2 %. Nutze es.

## MCP und Claude-Skill

Phronesis kann in Claude NSE-Skripte aus Nmap-XML ordnen, ohne einen Scan auszuführen. Einrichtung von Connector und Skill: [MCP-Anleitung](https://phronesis.34zy.red/de/mcp/).

## Dokumentation

- [Startseite](https://phronesis.34zy.red/de/)
- [Installation](https://phronesis.34zy.red/de/installation/)
- [Schnellstart](https://phronesis.34zy.red/de/quickstart/)
- [Das Modell](https://phronesis.34zy.red/de/modele/)
- [Benchmark](https://phronesis.34zy.red/de/benchmark/)
- [NSE-Bibliothek](https://phronesis.34zy.red/de/guide/bibliotheque-nse/)
- [Vorschläge und Templates](https://phronesis.34zy.red/de/guide/suggestions/)
- [Verwendung](https://phronesis.34zy.red/de/guide/utilisation/)
- [Funktionsweise](https://phronesis.34zy.red/de/guide/architecture/)
- [Sicherheit](https://phronesis.34zy.red/de/guide/securite/)
- [Bereitstellung](https://phronesis.34zy.red/de/guide/deploiement/)
- [Lizenz und Links](https://phronesis.34zy.red/de/guide/references/)

## Einschränkungen

- Ein Vorschlag bedeutet nicht, dass Ziel oder Umfang freigegeben sind.
- Der Benchmark stammt aus einem kontrollierten Labor, nicht aus echten Kundenprojekten.
- `STOP` ist in neuen Umgebungen schwach: Es trifft in 7 von 44 neuen Kontexten, die kein Skript brauchen.
- `--run` führt die vorgeschlagenen Skripte tatsächlich aus. Prüfe vorher Befehl, Skript und Ziel.
- Eigene NSE-Skripte sind ausführbarer Code, den du selbst mitbringst.

## Lizenz

Projekt und Modell stehen unter der Apache-2.0-Lizenz. Siehe `LICENSE`.

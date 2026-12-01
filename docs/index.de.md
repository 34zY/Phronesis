<div class="ph-banner" markdown="1">

![Phronesis, NSE-Skriptauswahl für Nmap](assets/phronesis-banner.webp)


<img src="assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**Die Auswahl für Nmap-NSE-Skripte, die berücksichtigt, was der Scan schon weiß.**

Phronesis bekommt den Zustand eines Scans – offene Ports, erkannte Dienste und bereits gesammelte Ergebnisse – und eine Liste von Kandidatenskripten. Zurück kommt eine einzige Skript-ID, oder `STOP`, wenn sich keines lohnt. Der Wrapper zeigt den passenden Nmap-Befehl an, ohne ihn auszuführen.

[:fontawesome-brands-github: Phronesis-Repository auf GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Modellkarte](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Lizenz Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Entscheidung offline](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Plattformen](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">In-Sample-Ergebnisse</span>

![Phronesis ordnet bis zu 4 NSE-Skripte pro Port, mit Wahrscheinlichkeiten und STOP](assets/phronesis-suggest.gif)

## Start mit einem Befehl

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Dieser Befehl analysiert eine Demo-XML-Datei, ohne Netzwerkverkehr zu erzeugen. Er zeigt das gewählte Skript und den passenden Nmap-Befehl an, führt ihn aber nicht aus. Falls du noch nichts installiert hast, beginne mit der [Installation](installation.md) und folge dann dem [Schnellstart](quickstart.md).

## Was das Projekt macht

- Analysiert eine vorhandene Nmap-XML-Datei und wählt pro Port ein Skript, oder `STOP`.
- Liest XML von der Standardeingabe, damit funktioniert `nmap ... -oX - cible | phronesis`.
- Kann auf einem autorisierten Ziel eine `-sV`-Erkundung starten, bevor es ein Skript vorschlägt.
- Führt ein Skript nur aus, wenn du ausdrücklich `--run` angibst.
- Bringt eine einsatzbereite NSE-Bibliothek mit, inklusive eines automatischen Pools, der auf offizielle, ungefährliche Skripte beschränkt ist.
- Läuft lokal auf der CPU, ohne Netzwerkaufrufe für die Entscheidung.

## Gemessene Ergebnisse

Auf 171 Laborkontexten. Die beiden modellbasierten Methoden nutzen denselben Prompt und dieselben Parameter; die übrigen Zeilen dienen als Vergleichswerte:

| Methode | Übereinstimmung mit optimaler Aktion | Übereinstimmung ohne STOP | Mittlerer Regret | STOP | Ungültige Ausgaben |
|---|---:|---:|---:|---:|---:|
| Immer STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Einfache Regel | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, Ranking (Top 1)** | **87,1 %** | nicht gemessen | **0,000081** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0, striktes JSON | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, JSON-Schema | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Orakel (Obergrenze) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Das GGUF mit JSON-Schema trifft die optimale Aktion in 94,2 % der 171 Kontexte; ohne Schema sind 8,2 % seiner Antworten ungültig. Die Safetensors-Zeile ist der Ranking-Pfad (`suggest`), gemessen ohne Generierung.

!!! warning "In-Sample-Ergebnis – und Versagen außerhalb des Trainings"
    Diese 171 Kontexte wurden zum Training des Teachers verwendet. Auf 124 Kontexten außerhalb des Korpus liegt der strikte Top-1-Wert bei 13,7 %, `STOP` trifft bei 7 von 44 Kontexten, die kein Skript brauchen, und diese 124 Kontexte dienten auch zur Auswahl dieser Version. Die Tabelle beschreibt also vor allem bereits gesehene Situationen. Details und Grenzen findest du im [Benchmark](benchmark.md).

## Bekannte Grenzen

- Eine Empfehlung bestätigt weder das Ziel noch den Umfang des Auftrags.
- Der Benchmark lief in einem kontrollierten Labor, nicht bei Kundeneinsätzen.
- `--run` führt die vorgeschlagenen Skripte wirklich aus. Prüfe Befehl, Skript und Ziel, bevor du es nutzt.
- Eigene NSE-Skripte sind ausführbarer Code, den der Nutzer selbst mitbringt.

## Wie es weitergeht

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### Installieren

Mindestens Python 3.10, PyTorch, dann die Umgebung und die Abhängigkeiten. Das Modell kommt mit dem Repository, nicht mit dem pip-Paket.

[Installation](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### Ausprobieren

Eine Demo-XML-Datei, kein Netzwerkverkehr. Deine erste Entscheidung mit einem Befehl.

[Loslegen](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### Verstehen

Ranking der Kandidaten, bedingte Wahrscheinlichkeiten, Benchmarks und Grenzen.

[Vorschläge](guide/suggestions.md){ .md-button }

</div>

</div>

| Seite | Wofür |
|---|---|
| [Verwendung](guide/utilisation.md) | Optionen, Ausgabeformate, Pipes, Exit-Codes |
| [MCP und Claude-Skill](mcp.md) | Claude-Connector, Skill, Grenzen und Fehlersuche |
| [NSE-Bibliothek](guide/bibliotheque-nse.md) | Mitgelieferte Skripte, eigene Skripte, Updates |
| [Das Modell](modele.md) | Eingabeformat, erwartete Ausgabe, llama.cpp |
| [Benchmark](benchmark.md) | Zahlen, Protokoll, Grenzen |
| [Sicherheit](guide/securite.md) | Umfang, Ausführung, Daten |
| [Bereitstellung](guide/deploiement.md) | Installation auf einem anderen Rechner, air-gapped |
| [Demos](guide/showcase.md) | Echte Beispiele und GIFs |
| [Lizenz und Links](guide/references.md) | Lizenz, Quellen, Kontakt |

## Unterstütze das Projekt

Das Projekt ist frei und braucht kein Konto. Ein Stern, ein Like oder eine Rückmeldung, wie du es nutzt, hilft schon viel.

[:fontawesome-brands-github: Stern auf GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Modellkarte liken](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: Auf GitHub sponsern](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: Einen Kaffee spendieren](https://buymeacoffee.com/34zy){ .md-button }

Gib dem Projekt einen Stern auf GitHub, like die Modellkarte auf Hugging Face, spendier einen Kaffee oder werde Sponsor: Alles hilft, und Rückmeldungen aus der Praxis noch mehr.


## Autor

Projekt und Modell von **34zY**. Den aktuellen Stand findest du auf [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis), die Modellkarte auf [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).

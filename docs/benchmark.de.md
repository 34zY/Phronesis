# Benchmark

## Was verglichen wurde

Fünf Vergleichszeilen auf denselben 171 Kontexten. Die ersten beiden verwenden das Modell nicht, die übrigen nutzen denselben Prompt und dieselben Einstellungen:

- **Immer STOP**: startet nie ein Skript.
- **Einfache Regel**: feste Priorität unter den Kandidaten, `STOP`, wenn keiner passt.
- **Phronesis Safetensors**: das Modell, das `nmap_select.py` und der `suggest`-Pfad nutzen.
- **Phronesis GGUF Q8_0**: das portable Format für llama.cpp, mit striktem JSON oder mit `json_schema`.
- **Orakel**: die für jeden Kontext beobachtete beste Aktion. Es ist eine theoretische Obergrenze, keine ausführbare Methode.

Der Datensatz enthält 171 Laborkontexte, verteilt auf 57 Familien mit 3 Zuständen pro Familie. Bei 114 Kontexten ist die beste Entscheidung `STOP`. Bei 57 bringt eine Aktion einen Gewinn. Das Decoding ist greedy, mit 32 Tokens und festem Seed.

Der **Regret** ist der Abstand zwischen der Belohnung der besten Aktion und der der gewählten. Niedriger ist besser. Die Spalte **Übereinstimmung ohne STOP** zählt nur die 57 Kontexte, in denen eine Aktion nützlich ist. Eine **ungültige Ausgabe** ist eine Antwort, die weder eine gelieferte ID noch `STOP` ist.

## Ergebnisse

Aktuelle Version, in-sample (diese Kontexte wurden im Training verwendet):

| Methode | Übereinstimmung mit optimaler Aktion | Übereinstimmung ohne STOP | Mittlerer Regret | STOP | Ungültige Ausgaben |
|---|---:|---:|---:|---:|---:|
| Immer STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Einfache Regel | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, Ranking (Top 1)** | **87,1 %** | nicht gemessen | **0,000081** | 66,7 % | 0 % |
| Phronesis Safetensors, freie Generierung | 94,3 % der gültigen Antworten | nicht gemessen | nicht gemessen | nicht gemessen | 8,2 % |
| Phronesis GGUF Q8_0, striktes JSON | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, JSON-Schema | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Orakel (Obergrenze, nicht ausführbar) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Latenz auf der CPU (16 Threads, 64 GB RAM), aktuelle Version: Median 2,5 s für Safetensors (153 Testkontexte), Median 1,7 s und p95 1,9 s für GGUF (171 Kontexte). Die Vorgängerversion ergab auf einer CPU mit 16 Threads und 64 GB RAM Mediane von 7,4 s für Safetensors und 1,8 s für GGUF. Auf der GPU (RTX 4070 Ti SUPER) liegt die mediane Bewertungszeit pro Kontext auf dem Test bei 0,56 s.

## Lesart

Mit `json_schema` trifft das GGUF die optimale Aktion in 94,2 % der Kontexte und erzeugt keine ungültige Ausgabe. Ohne Schema sind 8,2 % seiner Antworten nicht verwertbar, wegen Markdown-Fences oder einer erfundenen ID. Der `suggest`-Pfad und die freie Generierung liefern bei jeder gültigen Testantwort dieselbe Entscheidung.

Immer STOP erreicht 66,7 % Übereinstimmung nur, weil 114 der 171 Kontexte `STOP` als richtige Antwort haben. Es findet keine der 57 nützlichen Aktionen. Die einfache Regel hält nie an und trifft selten die richtige Aktion, ihr Regret ist aber trotzdem besser als der von Immer STOP.

Die STOP-Rate von 66,7 % spiegelt die Zusammensetzung des Datensatzes wider. Sie heißt nicht, dass in der Praxis ein Drittel der Scans entfallen könnte.

## Grenzen

- **Dies ist kein Generalisierungstest.** Die 171 Kontexte wurden im Training verwendet. Der Benchmark misst bereits gesehene Situationen.
- Das Labor ist kontrolliert: bekannte Dienste und Versionen, keine Kundenprojekte.
- Ein einziger Durchlauf, ein Seed, greedy Decoding.
- Latenzen hängen von Maschine und Auslastung ab.
- Die beiden Formate teilen dieselben Gewichte, aber die Q8_0-Quantisierung ändert die Entscheidungen, solange keine Grammatik erzwungen wird.
- Der Benchmark misst das Modell auf festen Kandidatenlisten. Die mitgelieferte Bibliothek kann im echten Einsatz andere Kandidaten vorschlagen.

## Schnellprüfung

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Dieser Befehl prüft, dass das Modell lädt und auf dem Demo-XML ein Skript wählt, ganz ohne Netzwerkverkehr. Er ist keine Reproduktion der Tabelle.

!!! note "Reproduktionsdaten"
    Die Trainings- und Auswertungskontexte sind nicht im Repository veröffentlicht. Die Messbefehle auf dieser Seite dokumentieren das Protokoll. Die Rohergebnisse liegen in `reports/`.

## Klassifizierte Vorschläge

Der Pfad `phronesis suggest` bewertet jeden Kandidaten der Liste mit demselben Modell und normalisiert die Scores.

Messungen bei Temperatur 1,0 (der ausgelieferte Wert). Der Testsplit stammt aus dem Destillationskorpus: Diese Zahlen sind **in-sample**.

| Split | Kontexte | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Median (GPU) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 bis 91,2) | 0,921 | 0,9997 | 0,286 | 0,150 | 0,063 | 66,7 % | 0,000081 | 0,56 s |

Auf dem Test beträgt die Top-1-Übereinstimmung zwischen Sequenz-Ranking und Generierung 100 % bei gültigen Antworten: Das Ranking reproduziert die Entscheidung des Einzelaktionsmodus. Der NDCG liegt nahe 1, weil die Belohnungen der Kandidaten sehr dicht beieinanderliegen; das nützliche Signal liegt in Top-1, MRR und Regret.

## Außerhalb des Trainings

Die 171 Testkontexte sind im Destillationskorpus enthalten. Um etwas anderes zu messen, wurden 124 Kontexte aus `rlvr-53`, `rlvr-real` und `rlvr-synth` entnommen, die in den Destillationszeilen fehlen. Der Nachweis der Nicht-Überschneidung ist exakt: null identische Eingaben mit den destillierten Zeilen. Neunzehn Kontexte bleiben nach Maskierung von Host, Port und Dienst nahe dran.

Diese 124 Kontexte dienten zuerst zur Diagnose der Vorgängerversion und dann zur Auswahl der aktuellen. Sie sind deshalb kein sauberer Validierungsdatensatz mehr, sondern eine Kontrolle.

| Datensatz | Kontexte | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,921 | 0,9997 | 0,286 | 0,063 | 66,7 % | 0,000081 |
| neu, Kontrolle | 124 | **13,7 %** | 0,368 | 0,596 | 2,625 | 0,216 | 9,7 % | 0,127 |

Von diesen 124 Kontexten haben 80 mindestens ein nützliches Skript (Belohnung über 0,01 des Maximums), 44 haben keines. Gemessen an den 124, mit dem bestplatzierten nützlichen Skript:

| Kennzahl | Wert |
|---|---:|
| Nützliches Skript auf Platz 1 | 65,0 % |
| Nützliches Skript auf Platz 3 | 76,3 % |
| Nützliches Skript auf Platz 5 | 92,5 % |
| `STOP` gewählt, obwohl nichts nützlich ist | 7 von 44 |
| `STOP` gewählt, obwohl ein Skript nützlich wäre | 2 von 80 |

Der strikte Top-1-Wert ist niedrig, weil das exakt optimale Skript in diesen Zuständen nur eine von mehreren vernünftigen Wahlen ist. Das Ranking hält besser als der strikte Top-1-Wert. Die Entscheidung zum Anhalten bleibt die Schwachstelle: Das Modell schlägt Skripte vor, wo ein Mensch aufhören würde.

Die ausgelieferte `nseft/calibration.json` bleibt bei `calibration_scope: none`, Temperatur 1.0, `calibrated: false`. Auf dem Kontrollsatz minimiert eine Temperatur von 3,0 die NLL; sie senkt den ECE von 0,216 auf 0,043, ohne den Top-1-Wert zu ändern. Sie wird nicht ausgeliefert, weil diese Kontexte schon zur Modellwahl dienten.

Praktische Folge: Die angezeigten Wahrscheinlichkeiten sind nur auf Zuständen nahe am Trainingslabor sinnvoll. Bei einem unbekannten Ziel oder Umfeld ist die Empfehlung nicht verlässlich.

!!! warning "Schutzregel"
    `phronesis suggest` markiert jeden Port, dessen Zustand außerhalb des Trainingsbereichs liegt, also mehr als 14 Kandidaten oder mehr als 1.572 Prompt-Tokens. Die JSONL-Ausgabe trägt dann `"in_training_range": false`, und eine Warnung fasst zusammen, wie viele Ports betroffen sind.

```powershell
python scripts\benchmark_suggestions.py --split-dir data\rlvr-full\prepared --split test --generation
python scripts\benchmark_phronesis.py --split test --model-dir ship\hf --gguf ship\hf\phronesis-q8_0.gguf --json-schema

python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --generation --tag fresh
```

!!! warning "Die Kalibrierung schreibt standardmäßig `nseft/calibration.json`"
    `calibrate_probabilities.py` überschreibt die ausgelieferte Datei, wenn `--output` nicht angegeben ist. Die ausgelieferte Datei nennt `calibration_scope: none` und Temperatur 1.0. Ein In-sample-Fit ändert die angezeigten Wahrscheinlichkeiten: Halte `--output` auf eine separate Datei, bis der Frischdatensatz validiert ist.

`benchmark_suggestions.py` schreibt `reports/<tag>-<split>.json`, `.md`, `.csv` und die Scores pro Kontext. `benchmark_phronesis.py` misst das GGUF über `llama-server`, mit oder ohne `--json-schema`. `calibrate_probabilities.py` passt die Temperatur auf der Validierung an und schreibt auf Wunsch `nseft/calibration.json`.

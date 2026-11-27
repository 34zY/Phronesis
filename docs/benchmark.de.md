# Benchmark

## Was verglichen wurde

Fünf Vergleichszeilen auf denselben 171 Kontexten. Die ersten beiden kommen ohne Modell aus, die nächsten beiden nutzen denselben Prompt und dieselben Parameter:

- **Immer STOP**: startet nie ein Skript.
- **Einfache Regel**: feste Priorität unter den Kandidaten, `STOP`, wenn keiner passt.
- **Phronesis Safetensors**: das Modell, das `nmap_select.py` nutzt.
- **Phronesis GGUF Q8_0**: das portable Format für llama.cpp.
- **Orakel**: die beste beobachtete Aktion für jeden Kontext. Das ist eine theoretische Obergrenze, keine ausführbare Methode.

Der Datensatz umfasst 171 Laborkontexte, aufgeteilt in 57 Familien mit je 3 Zuständen. Bei 114 Kontexten ist `STOP` die beste Entscheidung. Bei 57 bringt eine Aktion einen Gewinn. Dekodiert wird greedy, mit 32 Tokens und festem Seed.

Der **Regret** ist die Differenz zwischen dem Reward der besten Aktion und dem der gewählten Aktion. Je niedriger, desto besser. Die Spalte **Übereinstimmung ohne STOP** zählt nur die 57 Kontexte, in denen eine Aktion nützlich ist. Eine **ungültige Ausgabe** ist eine Antwort, die weder eine übergebene ID noch `STOP` ist.

## Ergebnisse

| Methode | Übereinstimmung mit optimaler Aktion | Übereinstimmung ohne STOP | Mittlerer Regret | STOP | Ungültige Ausgaben |
|---|---:|---:|---:|---:|---:|
| Immer STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Einfache Regel | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87,1 %** | **61,4 %** | **0,000056** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25,7 % | 59,6 % | 0,0325 | 10,5 % | 1,2 % |
| Phronesis GGUF Q8_0, JSON-Schema | 24,6 % | 59,6 % | 0,0209 | 9,4 % | 0 % |
| Orakel (Obergrenze, nicht ausführbar) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Die Latenz wird pro Entscheidung gemessen, ohne Aufwärmphase, auf einer CPU mit 16 Threads und 64 GB RAM. Safetensors braucht im Median 7,4 s bei einem p95 von 8,5 s. GGUF braucht im Median 1,8 s bei einem p95 von 2,3 s.

## Einordnung

Das Safetensors-Modell stoppt bei allen 114 Kontexten, in denen `STOP` optimal ist, und stoppt nie bei den 57 handlungsrelevanten Kontexten. Bei diesen 57 wählt es 35-mal genau die optimale Aktion. Die übrigen Entscheidungen liegen nah am Optimum, daher der mittlere Regret von 0,000056.

„Immer STOP“ erreicht 66,7 % Übereinstimmung nur deshalb, weil 114 der 171 Kontexte `STOP` als richtige Antwort haben. Es findet keine der 57 nützlichen Aktionen. Die einfache Regel stoppt nie und findet selten die richtige Aktion, ihr Regret ist aber trotzdem besser als der von „immer STOP“.

Das GGUF Q8_0 trifft nicht dieselben Entscheidungen wie das Safetensors-Modell. Seine Tabellenzeile nutzt einen toleranten Parser, der Markdown-Fences entfernt. Bei striktem JSON lassen sich 54,4 % seiner Ausgaben nicht parsen. Selbst mit dem toleranten Parser stoppt es selten, und sein Regret bleibt bei 0,0325.

Die `STOP`-Quote von 66,7 % spiegelt die Zusammensetzung des Datensatzes wider. Sie bedeutet nicht, dass sich in der Praxis ein Drittel der Scans vermeiden lässt.

## Grenzen

- **Das ist kein Generalisierungstest.** Die 171 Kontexte wurden zum Training des Modells verwendet. Der Benchmark misst bereits gesehene Situationen.
- Das Labor ist kontrolliert: bekannte Dienste und Versionen, keine Kundenaufträge.
- Ein einziger Durchlauf, mit einem Seed und Greedy-Decoding.
- Die Latenzen hängen vom Rechner und seiner Auslastung ab.
- Beide Formate teilen dieselben Gewichte, aber die Q8_0-Quantisierung verändert die Entscheidungen.
- Der Benchmark misst das Modell auf festen Kandidatensätzen. Im echten Einsatz kann die mitgelieferte Bibliothek andere Kandidaten vorschlagen.

## Schnelltest

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Dieser Befehl prüft, ob das Modell lädt und auf der Demo-XML-Datei ein Skript wählt, ohne Netzwerkverkehr. Er reproduziert die Tabelle nicht.

!!! note "Daten zur Reproduktion"
    Die Trainings- und Evaluationskontexte sind nicht im Repository veröffentlicht. Die Messbefehle auf dieser Seite dokumentieren das Protokoll. Die Rohergebnisse liegen in `reports/`.

## Gerankte Vorschläge

Der Pfad `phronesis suggest` bewertet jeden Kandidaten der Liste mit demselben Modell und normalisiert dann die Scores. Die Befehle, die ihn offline und ohne Netzwerkverkehr messen, stehen weiter unten im Abschnitt „Außerhalb des Trainings“.

Messwerte bei Temperatur 1,0 (dem ausgelieferten Wert). Beide Splits stammen aus dem Destillationskorpus: Diese Zahlen sind **in-sample**.

| Split | Kontexte | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 bis 91,2) | 0,936 | 0,9999 | 0,587 | 0,233 | 0,120 | 66,7 % | 0,000056 | 12,7 s |
| validation | 147 | 86,39 % (81,6 bis 91,2) | 0,932 | 0,9999 | 0,565 | 0,237 | 0,123 | 66,7 % | 0,000039 | 16,1 s |

Diese Mediane stammen aus der Berechnung in bfloat16. Auf der CPU läuft das Modell inzwischen in float32. Auf den 171 Testkontexten ändern sich top-1, MRR, STOP und Regret nicht, NLL steigt von 0,587 auf 0,589, und der Median sinkt auf 0,37 s pro Kontext (`reports/suggestions-test-fp32-test.json`).

Auf dem Test-Split liegt die top-1-Übereinstimmung zwischen Sequenz-Ranking und Generierung bei 100 % über 171 Kontexte, ohne ungültige Ausgabe: Das Ranking reproduziert exakt die Entscheidung des Ein-Aktions-Modus. NDCG bleibt nahe 1, weil die Rewards der Kandidaten sehr eng beieinanderliegen; den aussagekräftigen Unterschied zeigen top-1, MRR und Regret. Der beste NLL ergibt sich bei einer Temperatur von 3,0, während der ausgelieferte Wert 1,0 ist: Das muss die Kalibrierung entscheiden, nicht diese Tabelle.

## Außerhalb des Trainings

Die 171 Benchmark-Kontexte sind Teil des Destillationskorpus. Um etwas anderes zu messen, wurden 124 Kontexte aus `rlvr-53`, `rlvr-real` und `rlvr-synth` genommen, die in `data/distill.jsonl` nicht vorkommen. Der Nachweis der Überschneidungsfreiheit ist exakt: null gemeinsame Identitäten mit den destillierten Zeilen. Neunzehn Kontexte bleiben nach dem Maskieren von Host, Port und Dienst ähnlich.

| Datensatz | Kontexte | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,936 | 0,9999 | 0,587 | 0,120 | 66,7 % | 0,000056 |
| frisch, außerhalb des Trainings | 124 | **0,81 %** | 0,135 | 0,153 | 6,522 | 0,657 | 0 % | 0,227 |

Das Modell generalisiert nicht auf diese Kontexte. Es antwortet nie `STOP`, obwohl 44 der 124 Kontexte `STOP` als optimale Aktion haben. Die frischen Zustände sind außerdem größer: 14 Kandidaten und etwa 1.220 Prompt-Tokens, gegenüber 3 bis 5 Kandidaten und 340 bis 590 Tokens im Trainingskorpus.

Zwei Prüfungen schließen einen Messfehler aus. Das Ranking hängt nicht von der Zahl der Kandidaten ab: Begrenzt man jede Zeile auf 3 Kandidaten, bleibt top-1 auf den frischen Daten bei 6,0 %. Und eine Temperaturanpassung auf diesem frischen Datensatz, mit 86 Anpassungs- und 38 Validierungskontexten, ergibt eine Temperatur von 10,0, die Obergrenze des Rasters, bei einem top-1 von 2,6 % auf der Validierung. Das Modell liegt bei diesen Zuständen also falsch und ist dabei zu selbstsicher.

Die ausgelieferte Datei `nseft/calibration.json` bleibt bewusst unverändert: `calibration_scope: none`, Temperatur 1,0, `calibrated: false`. Der vollständige Bericht liegt in `reports/calibration-fresh.json`.

Praktische Folge: Die angezeigten Wahrscheinlichkeiten sind nur bei Zuständen aussagekräftig, die dem Labor des Trainingskorpus ähneln. Bei einem unbekannten Ziel oder einer unbekannten Umgebung ist die Empfehlung nicht verlässlich.

!!! warning "Schutzmechanismus"
    `phronesis suggest` markiert jeden Port, dessen Zustand außerhalb des Bereichs des Trainingskorpus liegt, also mehr als 5 Kandidaten oder mehr als 677 Prompt-Tokens. Die JSONL-Ausgabe enthält dann `"in_training_range": false`, und eine Warnung fasst zusammen, wie viele Ports betroffen sind.

```powershell
python scripts\benchmark_suggestions.py --split test --generation
python scripts\measure_agreement.py

python scripts\build_fresh_contexts.py
python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --tag fresh
python scripts\calibrate_probabilities.py --rows reports\fresh-test.rows.jsonl --fresh --allow-calibrated --output reports\calibration-fresh.json
```

!!! warning "Die Kalibrierung schreibt standardmäßig `nseft/calibration.json`"
    `calibrate_probabilities.py` ersetzt die ausgelieferte Datei, wenn `--output` nicht angegeben ist. Die ausgelieferte Datei nennt `calibration_scope: none` und eine Temperatur von 1,0. Eine In-Sample-Anpassung verändert die angezeigten Wahrscheinlichkeiten: Lass `--output` auf eine separate Datei zeigen, solange der frische Datensatz nicht validiert ist.

Der frische Datensatz enthält 124 Kontexte, davon 118 eindeutige Einträge. Neunzehn sind `near`: Ihr Zustand wird nach dem Maskieren von Host, Port und Dienst identisch mit einem destillierten Zustand. Die Option `--exclude-near` von `calibrate_probabilities.py` entfernt sie für eine strengere Anpassung.

`benchmark_suggestions.py` schreibt `reports/suggestions-<split>.json`, `.md`, `.csv` und die Scores pro Kontext. `measure_agreement.py` vergleicht das top-1 der Sequenz mit dem top-1 der Generierung auf denselben Prompts. `calibrate_probabilities.py` passt die Temperatur auf der Validierung an und schreibt `nseft/calibration.json`.

Messungen auf den Splits von `data/rlvr-full/prepared` bleiben **in-sample**: `rlvr-full2`, das für die Destillation genutzt wurde, enthält dieselben Kontexte. Die Kontexte `rlvr-53`, `rlvr-real` und `rlvr-synth` kommen in `data/distill.jsonl` nicht vor und dienen als frischer Datensatz. `calibrated: true` erfordert eine separate Validierung auf diesem frischen Datensatz, keine Anpassung auf denselben Zeilen.

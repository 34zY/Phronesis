# Vorschläge, Wahrscheinlichkeiten und Templates

`phronesis suggest` ordnet pro Port mehrere Skripte, statt nur eines auszuwählen. Jeder Kandidat bekommt einen Sequenz-Score und eine Wahrscheinlichkeit, die von der übergebenen Liste abhängt.

## Verwendung

```powershell
phronesis suggest --xml examples\demo-scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 8
```

Wichtigste Optionen:

- `--max-candidates N`: Anzahl der pro Port bewerteten Skripte, standardmäßig 24.
- `--all-candidates`: bewertet den gesamten gefilterten Pool, statt ihn zu begrenzen.
- `--top-k N`: Anzahl der angezeigten Vorschläge.
- `--min-prob P`: blendet Vorschläge unterhalb dieser Schwelle aus.
- `--stop-threshold P`: entscheidet STOP, wenn dessen Wahrscheinlichkeit diese Schwelle überschreitet.
- `--all-scripts`: nimmt die sicheren Community-Skripte in den Pool auf.
- `--allow-risky`: erlaubt die offiziellen Skripte aus intrusive, brute, dos, exploit, malware und fuzzer.
- `--allow-external`: erlaubt Skripte, die einen Drittanbieterdienst kontaktieren.
- `--templates DOSSIER`: lädt YAML-Templates.
- `--profile FICHIER`: lädt ein Profil mit Standardwerten.
- `--explain`: ergänzt die Gründe aus den Templates. Ohne Template kommt nichts hinzu.

## Ehrlich über Wahrscheinlichkeiten

Das Modell wurde auf `rlvr-full2` destilliert, das die Validierungs- und Test-Splits des Benchmarks enthält. Die auf diesen Kontexten angezeigten Wahrscheinlichkeiten sind daher **in-sample** und hängen von der Kandidatenliste ab. Die ausgelieferte Datei enthält `calibration_scope: none`; ein Geltungsbereich `in_sample` erscheint erst nach einer Anpassung, und `fresh_contexts` setzt den frischen Datensatz voraus. Lies sie nicht als validierte Entdeckungshäufigkeit.

Die Temperatur der Softmax wird mit `scripts/calibrate_probabilities.py` eingestellt, durch Minimierung der NLL. Die Anpassung macht aus dem Score keine validierte Wahrscheinlichkeit; um `calibrated: true` zu schreiben, braucht es weiterhin einen gelabelten frischen Datensatz, der nachweislich nicht in `data/distill.jsonl` vorkommt.

Die Datei `nseft/calibration.json` dokumentiert die gewählte Temperatur, den Geltungsbereich und die Grenzen. Die ausgelieferte Version wurde nicht angepasst: `temperature` ist 1,0, `calibration_scope` ist `none` und `calibrated` ist `false`. Der beste NLL auf dem Validierungs-Split liegt bei etwa 3,0, aber solange der frische Datensatz nicht gemessen ist, wird keine Anpassung veröffentlicht.

Persönliche Skripte werden zero-shot bewertet. Ihr Score spiegelt wider, wie plausibel ID und Beschreibung sind, keine validierte Wahrscheinlichkeit.

## Templates

Ein Template ist eine YAML- oder JSON-Datei ohne Code. Es gleicht den Nmap-Zustand ab und passt die Kandidaten an:

```yaml
schema: 1
id: http-any-port
when:
  service: [http, https, domain]
  product: ["*nginx*", "*apache*", "*httpd*"]
apply:
  scripts: ["http-*", "ssl-*"]
  add: ["http-title"]
  exclude: ["http-brute", "*-dos"]
  logit_boost: 0.7
  stop: false
```

- `when`: UND-Bedingungen; Listen sind ODER; Globs ignorieren Groß- und Kleinschreibung.
- `scripts`: bereits vorhandene Kandidaten, die verstärkt werden sollen.
- `add`: fügt ein Skript aus dem Katalog hinzu, aber nur, wenn die Sicherheitsfilter es erlauben.
- `exclude`: entfernt Kandidaten; hat Vorrang vor Boosts.
- `logit_boost`: additive Anpassung im Logit-Raum.
- `stop`: erzwingt STOP für passende Ports.

Mitgelieferte Beispiele: `templates/http-any-port.yaml`, `templates/wordpress.yaml`.

## Profile

Ein YAML- oder JSON-Profil legt die Standardwerte einer Sitzung fest, ohne Code:

```powershell
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Es kann Templates, den Pool, `top_k`, `max_candidates`, `min_prob`, `stop_threshold`, das Format, Pfade und das Device festlegen. Ausdrücklich auf der Kommandozeile übergebene Optionen haben Vorrang. Relative Pfade gehen vom Ordner des Profils aus. Ein Profil über 64 KiB oder mit einem unbekannten Schlüssel wird abgelehnt.

## Persönliche Skripte

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
```

Ein persönliches Skript wird automatisch einbezogen, wenn es dokumentiert, als sicher eingestuft und in einem eigenen Ordner abgelegt ist. Skripte ohne Beschreibung oder ohne Kategorien bleiben explizit. Bei doppelten IDs gewinnt standardmäßig das offizielle Skript; `--personal-overrides` kehrt die Priorität um.

## Datenbank aktualisieren

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online
phronesis update-db --rollback
```

`update-db` baut eine Staging-Bibliothek, prüft Hashes und Katalog, sichert die alte Bibliothek und ersetzt sie dann. Modell, Templates und persönliche Skripte bleiben unberührt. Während des Updates wird kein Skript ausgeführt. Die Registry pinnt die SHA-256-Prüfsummen der Archive und greift nur mit `--online` auf das Netzwerk zu. Quellen ohne Lizenz werden mit einer Warnung aufgenommen; `--strict-license` blockiert sie. Siehe [NSE-Bibliothek](bibliotheque-nse.md).

## Grenzen

- Eine Wahrscheinlichkeit hängt von der übergebenen Liste ab; ein zusätzlicher Kandidat verändert die Werte.
- Der Score ist eine Summe von Log-Wahrscheinlichkeiten, ohne Längennormalisierung: Eine lange ID kann leicht benachteiligt werden.
- Auf der CPU läuft das Modell in float32. Die Bewertung kostet auf dem Test-Split im Median 1,7 bis 2,6 s pro Port bei 3 bis 5 Kandidaten, Prompt inklusive, und etwa 6,8 s bei 14 Kandidaten. Der Aufwand wächst mit der Zahl der Kandidaten und der Länge des Prompts.
- Ein Port mit mehr als 14 Kandidaten oder mehr als 1.572 Prompt-Tokens liegt außerhalb des Trainingsbereichs. `suggest` meldet das mit einer Warnung und mit `"in_training_range": false` im JSONL. Außerhalb des Trainings liegt der strikte Top-1-Wert auf dem Kontrollsatz bei 13,7 %.
- Templates können die Sicherheitsfilter nicht umgehen.
- `update-db` prüft die Integrität über Hash und Commit, nicht die Authentizität einer kompromittierten Quelle.

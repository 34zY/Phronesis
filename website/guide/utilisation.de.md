# Verwendung

## Offline-Analyse

Ausgehend von einer vorhandenen Nmap-XML-Datei:

```powershell
phronesis --xml .\scan.xml --top 8
```

Mit dem XML musst du für die Analyse kein Nmap ausführen. Das Modell und die NSE-Bibliothek brauchst du trotzdem.

## Nmap-Pipe

```powershell
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` ist Pflicht: Nmap muss das XML auf stdout schreiben. `phronesis` liest dieses XML und gibt eine Zeile pro Port aus. Die Pipe funktioniert auch mit `--xml -`.

Unter PowerShell 5.1 kann die Pipe das XML neu kodieren. Tritt der Fehler auf, nutze `cmd /c` oder führe die Pipe in WSL aus.

## Scan im Labor

```powershell
phronesis 192.0.2.10 -p 80,443
```

Das Beispiel nutzt eine Adresse, die für Dokumentationszwecke reserviert ist. Ersetze sie in deinem Labor durch ein Ziel, dessen Umfang du kontrollierst.

Der Wrapper startet eine `-sV`-Erkundung und schlägt dann pro Port ein Skript vor. `--run` führt die vorgeschlagenen Skripte aus. Prüfe Befehl, Skript und Ziel, bevor du es nutzt.

## Ausgabeformate

- Standardmäßig eine Zeile pro Port: `host:port/tcp [service] script`.
- `--format jsonl` oder `-json`: ein JSON-Objekt pro Entscheidung.
- `--commands`: nur die Nmap-Befehle.
- `--table`: eine im Terminal gut lesbare Tabelle.
- `--silent`: blendet `[INF]`-Meldungen aus, behält Ergebnisse und Fehler.

Beispiele:

```powershell
phronesis --xml scan.xml --format jsonl
phronesis --xml scan.xml --table
nmap -Pn -sV -oX - 10.10.10.5 | phronesis --commands
```

Die Meldungen `[INF]`, `[WRN]` und `[ERR]` gehen auf stderr. Die Ergebnisse gehen auf stdout, sodass du sie umleiten oder parsen kannst.

Beispiel für die Standardausgabe:

```text
192.0.2.10:80/tcp [http] http-title
192.0.2.10:443/tcp [https] STOP
```

`STOP` bedeutet, dass sich für diesen Port kein Skript aus dem Pool lohnt.

## Exit-Codes

| Code | Bedeutung |
|---:|---|
| 0 | Erfolg |
| 1 | Fehler, zum Beispiel Modell nicht gefunden oder Ausführung fehlgeschlagen |
| 2 | Ungültiges Argument, unlesbares XML oder leere Standardeingabe |

## Nützliche Optionen

| Option | Wirkung |
|---|---|
| `--xml FICHIER` | Analysiert ein vorhandenes XML, oder `-` für stdin |
| `-p PORTS` | Begrenzt die Ports der einfachen Erkundung |
| `--top N` | Begrenzt die Zahl der Kandidaten, die an das Modell gehen |
| `--scripts LISTE` | Erzwingt eine Kandidatenliste |
| `--allow-risky` | Erlaubt die offiziellen Skripte aus intrusive, brute, dos, exploit, malware und fuzzer |
| `--all-scripts` | Nimmt die sicheren Community-Skripte in den automatischen Pool auf |
| `--allow-external` | Erlaubt Skripte, die Dritte kontaktieren |
| `--method` | Engine des Ein-Aktions-Modus: `sequence` oder `generative`. `suggest` nutzt immer `sequence` |
| `--no-templates` | Ignoriert alle Vorschlags-Templates |
| `--datadir DOSSIER` | Nutzt ein anderes Wurzelverzeichnis für die NSE-Bibliothek |
| `--model-dir DOSSIER` | Gibt einen anderen Modellordner an |
| `--device cpu|cuda:0` | Wählt die Hardware für die Inferenz |
| `--timeout SECONDES` | Timeout für Nmap-Befehle |
| `--run` | Führt die vorgeschlagenen Skripte aus |
| `-o FICHIER` | Schreibt die Ergebnisse in eine Datei |
| `-nc` | Schaltet Farben ab |
| `-v` | Zeigt Befehle und Details an |

## Auswahl der Kandidaten

`--top` begrenzt die Zahl der Kandidaten, die an das Modell gehen. `--scripts` erzwingt eine bestimmte Liste. Ohne diese Optionen baut der Wrapper eine Liste anhand von Dienst und Port.

Der automatische Pool enthält nur offizielle Skripte, deren Kategorien `safe`, `default`, `discovery`, `version`, `vuln`, `auth` oder `info` umfassen. Riskante Skripte erfordern `--allow-risky`, Community-Skripte `--all-scripts`, externe Skripte `--allow-external`. Ein dokumentiertes, sicheres persönliches Skript kommt automatisch dazu, sobald `--personal-dir` auf seinen Ordner zeigt. `--scripts` erzwingt eine bestimmte Liste, ohne diese Filter anzuwenden. Siehe [NSE-Bibliothek](bibliotheque-nse.md).

## Persönliche Skripte

Einen persönlichen Ordner aktivierst du mit `--personal-dir` oder mit `personal_dir` in einem Profil; erst das löst die automatische Aufnahme dokumentierter, sicherer Skripte aus. Die Variable `NSE_PERSONAL` dient nur dazu, ein über `--scripts` übergebenes Skript zu finden. Phronesis nutzt das Nmap im PATH; ist Nmap unter Windows nicht nativ installiert, läuft es über WSL – verwende dann Pfade, die aus WSL sichtbar sind.

Persönliche Skripte werden anhand ihrer Beschreibung berücksichtigt. Prüfe ihren Inhalt vor jeder Ausführung: Es sind ausführbare Programme, keine bloßen Daten.

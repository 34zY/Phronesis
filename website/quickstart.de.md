# Schnellstart

Drei Befehle genügen, um zu sehen, wie Phronesis anhand einer Demo-XML-Datei ein Skript auswählt – ohne Netzwerkverkehr.

!!! info "Bevor du loslegst"
    Mindestens Python 3.10 (getestet mit 3.11), PyTorch und die Abhängigkeiten müssen installiert sein. Falls noch nicht geschehen, folge der [Installation](installation.md).

## 1. Erster Offline-Test

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Phronesis liest die Fakten, die der Scan schon kennt, wählt höchstens ein Skript pro Port oder antwortet `STOP` und zeigt dann den passenden Nmap-Befehl an. `--top 8` begrenzt die Kandidatenliste, die an das Modell geht.

!!! warning "Nichts wird ausgeführt"
    Standardmäßig zeigt der Befehl nur einen Vorschlag an. Es wird kein NSE-Skript gestartet. `--run` führt die gewählten Skripte tatsächlich aus.

## 2. Deinen eigenen Scan analysieren

=== "Vorhandenes XML"

    ```powershell
    phronesis --xml chemin\vers\scan.xml --top 8
    ```

    Die Ausgabe nennt das gewählte Skript und einen kopierfertigen Nmap-Befehl.

=== "Über eine Pipe"

    ```powershell
    nmap -Pn -sV -oX - 10.10.10.5 | phronesis
    ```

    `-oX -` ist Pflicht, damit Nmap das XML auf die Standardausgabe schreibt. `phronesis` gibt eine Zeile pro Port aus.

=== "Direkter Scan"

    ```powershell
    phronesis 10.10.10.5 -p 80,443
    ```

    Diese Variante startet eine `-sV`-Erkundung und fordert dann pro Port eine Entscheidung an. Unter Windows nutzt Phronesis das Nmap im PATH und weicht notfalls auf WSL aus. Verwende sie nur bei einem autorisierten Ziel.

## 3. Ausgabeformat wählen

```powershell
phronesis --xml scan.xml --format jsonl   # un objet JSON par décision
phronesis --xml scan.xml --table          # tableau lisible
phronesis --xml scan.xml --commands       # commandes Nmap seules
```

Mit diesen Ausgaben bindest du Phronesis in ein Orchestrierungsskript ein.

## 4. Vollständiges Ranking anzeigen

Der Standardmodus liefert eine Aktion. `suggest` bewertet jeden Kandidaten und zeigt die Wahrscheinlichkeiten an:

```powershell
phronesis suggest --xml examples/quickstart-scan.xml --top-k 5
```

Im Textmodus nennt jede Zeile den Rang, das Skript und eine Wahrscheinlichkeit, die von der übergebenen Liste abhängt. `--explain` ergänzt die Gründe, wenn ein Template den Score verändert hat. `--format jsonl` ergänzt den Roh-Score und das Feld `calibrated`, das `false` bleibt, solange die Kalibrierung auf Kontexten außerhalb des Trainings noch aussteht.

!!! tip "Weiterführendes"
    [Vorschläge und Templates](guide/suggestions.md) behandelt Profile, Schwellenwerte und eigene Regeln. [NSE-Bibliothek](guide/bibliotheque-nse.md) erklärt, wie du eigene Skripte hinzufügst und die Datenbank aktualisierst.

## Alle Anwendungsfälle

| Fall | Befehl | Was passiert |
|---|---|---|
| Vorhandenes XML | `phronesis --xml scan.xml` | Eine Entscheidung pro Port |
| Aus einer gespeicherten XML-Datei | `cat scan.xml`, dann `phronesis` (Pipe, siehe unten) | Liest das XML von der Standardeingabe |
| Aus Nmap | `nmap -Pn -sV -oX -`, dann `phronesis` (Pipe) | Verkettet Scan und Entscheidung |
| Erkundung, dann Auswahl | `phronesis 10.10.10.5 -p 80,443` | Startet `-sV` und schlägt dann ein Skript vor |
| Echte Ausführung | `phronesis --xml scan.xml --run` | Führt die gewählten Skripte aus |
| Ranking | `phronesis suggest --xml scan.xml --top-k 5` | Bewertet die Kandidaten und zeigt Wahrscheinlichkeiten |
| Vollständiges Ranking | `phronesis suggest --xml scan.xml --all-candidates` | Bewertet den ganzen Pool, ohne Obergrenze durch den Vorfilter |
| Maschinenlesbare Ausgabe | `phronesis --xml scan.xml --format jsonl` | Ein JSON-Objekt pro Entscheidung |
| Lesbare Tabelle | `phronesis --xml scan.xml --table` | Ausgabe in Spalten |
| Nur Befehle | `phronesis --xml scan.xml --commands` | Keine Entscheidung, nur die Nmap-Befehle |
| Katalog | `phronesis --catalog` | Listet die NSE-Bibliothek |
| Integrität | `phronesis update-db --check` | Prüft die lokale Bibliothek |
| Simuliertes Update | `phronesis update-db --dry-run --source-dir D:\nse-scripts` | Bereitet das Update vor, ohne zu schreiben |
| Eigene Skripte | `phronesis --xml scan.xml --personal-dir .\mes-scripts` | Bezieht dokumentierte, sichere Skripte ein |
| Eigener Index | `phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl` | Schreibt den Katalog deiner Skripte |
| Templates | `phronesis suggest --xml scan.xml --templates templates` | Wendet deine Regeln für Boost, Ausschluss und Hinzufügen an |
| Ohne Templates | `phronesis --xml scan.xml --no-templates` | Ignoriert alle Templates |
| Profil | `phronesis --xml scan.xml --profile templates\example-profile.yaml` | Lädt Standardwerte |
| Version | `phronesis --version` | Zeigt die Version an |

Die beiden Pipe-Varianten, genau so, wie du sie eintippst:

```bash
cat scan.xml | phronesis
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

In PowerShell funktioniert auch `Get-Content scan.xml | phronesis`.

Ein paar nützliche Kombinationen:

```powershell
# Les 5 meilleurs candidats, avec les raisons issues des templates
phronesis suggest --xml scan.xml --templates templates --top-k 5 --explain

# Tout le pool, en JSON, pour un script d'orchestration
phronesis suggest --xml scan.xml --all-candidates --format jsonl > decisions.jsonl

# Scripts persos, classement restreint aux scripts sûrs
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 3

# Mode une action, exécution comprise, sur une cible autorisée uniquement
phronesis 10.10.10.5 -p 80,443 --run
```

!!! danger "Echter Verkehr"
    `phronesis 10.10.10.5` und `--run` erzeugen Verkehr und führen NSE-Skripte aus. Die Befehle `--xml`, `cat ... | phronesis` und `phronesis --catalog` arbeiten offline, ohne Verkehr.

## Übersicht

| Befehl | Wirkung |
|---|---|
| `phronesis --xml scan.xml` | Eine Entscheidung pro Port, nur Anzeige |
| `phronesis --xml scan.xml --run` | Führt die gewählten Skripte aus |
| `phronesis suggest --xml scan.xml --top-k 5` | Ranking der Kandidaten mit Wahrscheinlichkeiten |
| `phronesis --catalog` | Listet die NSE-Bibliothek |
| `phronesis update-db --check` | Prüft die Integrität der lokalen Bibliothek, ohne etwas zu ändern |

!!! danger "Umfang und Autorisierung"
    Phronesis prüft weder das Ziel noch deine Autorisierung. `--run` und der direkte Scan erzeugen echten Verkehr. Prüfe Ziel, Befehl und Umfang, bevor du irgendetwas ausführst.

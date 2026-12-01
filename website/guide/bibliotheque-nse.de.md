# Mitgelieferte NSE-Bibliothek

Phronesis bringt in `nse-library/` eine einsatzbereite NSE-Bibliothek mit. Für die üblichen Anwendungsfälle musst du nicht anderswo nach Skripten suchen.

## Inhalt

- 619 offizielle Skripte von Nmap 7.992 in `scripts/`.
- Die passende `nselib` in `nselib/`, die die meisten Skripte brauchen.
- 30 eindeutige Community-Ergänzungen in `community/`, darunter hackertarget, vulners, psc4re und persönliche Skripte.
- Vollständige Kopien der Sammlungen und die Duplikate in `sources/`, zur Nachvollziehbarkeit der Herkunft. Sie werden nicht automatisch geladen.
- `catalog.jsonl`, `manifest.json`, `LICENSES/` und `THIRD_PARTY_NOTICES.md`.

## Automatischer Pool

Standardmäßig schlägt die Auswahl nur offizielle Skripte vor, deren Kategorien `safe`, `default`, `discovery`, `version`, `vuln`, `auth` oder `info` umfassen. Ausgeschlossen sind Skripte aus `intrusive`, `brute`, `exploit`, `dos`, `malware`, `fuzzer` und `external` sowie Community- und persönliche Skripte.

So nutzt du sie trotzdem:

- `--scripts identifiant` erzwingt ein oder mehrere bestimmte Skripte.
- `--allow-risky` erlaubt die offiziellen Skripte aus intrusive, brute, dos, exploit, malware und fuzzer.
- `--all-scripts` nimmt die sicheren Community-Skripte in den automatischen Pool auf.
- `--allow-external` erlaubt `external`-Skripte, die Daten an Dritte senden.
- Ein dokumentiertes, sicheres persönliches Skript kommt automatisch dazu, sobald `--personal-dir` auf seinen Ordner zeigt. Andernfalls erzwingt `--scripts` es ausdrücklich.

Das Modell bekommt nur die ID und die `@output`-Beschreibung des Skripts. Der Kandidatenpool bestimmt, was es wählen kann.

## Test mit einem Community-Skript

Der folgende Test erzwingt einen Community-Kandidaten auf einem WordPress-Zustand. Da es nur eine mögliche Aktion gibt, prüft dieser Test den kompletten Ablauf und die Darstellung, nicht die Präferenz des Modells. `http-wordpress-info` stammt aus der hackertarget-Sammlung.

```powershell
phronesis --xml examples/community-scan.xml --scripts http-wordpress-info --silent
```

![Auswahl eines Community-Skripts](../assets/phronesis-community.gif)

`--all-scripts` nimmt die sicheren Community-Skripte in den automatischen Pool auf. Das Modell kann trotzdem ein offizielles Skript bevorzugen oder `STOP` antworten. Um ein bestimmtes Community-Skript zu testen, ist `--scripts` der explizite Weg.

## Lizenzen

Die offiziellen Nmap-Skripte stehen unter der Nmap Public Source License 0.95. Der Text liegt in `LICENSES/nmap-NPSL.txt`.

Community-Sammlungen behalten ihre eigenen Lizenzen. Sammlungen ohne LICENSE-Datei sind in `THIRD_PARTY_NOTICES.md` als `unlicensed` markiert. Ob sie weiterverbreitet werden dürfen, ist nicht geprüft. Lies die Hinweise, bevor du die Bibliothek erneut veröffentlichst.

## Bibliothek prüfen

```powershell
python tools/build_nse_library.py --check
```

Der Befehl prüft die SHA-256-Prüfsummen, den Katalog, die Eindeutigkeit der IDs und die Konsistenz von `script.db`. Es wird kein Skript ausgeführt.

## Bibliothek neu bauen

Gebaut wird aus den lokalen Sammlungen, ohne Netzwerk:

```powershell
python tools/build_nse_library.py --source D:\nse-scripts --dest nse-library --update
```

Der Befehl schreibt `catalog.jsonl`, `manifest.json` und `data/nse-catalog.jsonl` neu. Einen unerwarteten offiziellen Commit lehnt er ab, sofern du nicht `--allow-commit-mismatch` angibst.

## Verwendung mit Nmap

Der Wrapper übergibt `NMAPDIR` an das Nmap, das das Skript ausführt. Er nutzt nicht `--datadir`, weil das auch die Datendateien von Nmap ersetzen würde.

Unter Windows nutzt Phronesis das Nmap im PATH; läuft es über WSL, wird `NMAPDIR` in einen `/mnt/...`-Pfad umgewandelt. Prüfe in diesem Fall, ob der Ordner aus WSL lesbar ist.

## Bibliothek aktualisieren

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --source-dir D:\nse-scripts
phronesis update-db --rollback
```

Der Befehl baut eine Staging-Bibliothek, prüft Hashes und Katalog, sichert die alte Version und ersetzt sie dann. Persönliche Skripte, Templates und das Modell bleiben unberührt. Während des Updates wird kein Skript ausgeführt.

Die Registry `nseft-sources.json` fügt gepinnte Quellen hinzu:

```powershell
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
phronesis update-db --registry nseft-sources.json --source all
```

- `--source all` baut die Bibliothek aus der Registry neu auf: Sie kann etwas weniger Skripte enthalten als die aktuelle Installation. Die genaue Anzahl wird am Ende des Updates angezeigt.
- Ein Archiv wird nur akzeptiert, wenn seine SHA-256-Prüfsumme dem in der Registry gepinnten Wert entspricht.
- Kein Netzwerkzugriff ohne ausdrückliches `--online`. Mit `--archive` kannst du eine bereits heruntergeladene Datei verwenden.
- Quellen ohne Lizenz werden mit einer Warnung und den üblichen Hinweisen aufgenommen; `--strict-license` blockiert sie. `--force` akzeptiert zusätzlich ein Archiv, dessen SHA-256 nicht gepinnt ist.
- Eine deklarierte Ed25519-Signatur wird geprüft, wenn das Modul `cryptography` installiert ist. Andernfalls bricht das Update ab. Die mitgelieferte Registry deklariert keine Signatur: Die Integrität beruht auf der gepinnten SHA-256-Prüfsumme, nicht auf der Authentizität der Quelle.
- `--dry-run` baut und prüft in einem temporären Ordner, ohne in die Bibliothek zu schreiben.
- `--rollback` stellt die letzte Sicherung wieder her.

## Persönliche Skripte

Einen eigenen Ordner für persönliche Skripte kannst du mit `phronesis index --personal DIR --output FILE` indexieren und dann mit `phronesis suggest --personal-dir DIR` nutzen. Dokumentierte, sichere Skripte werden automatisch einbezogen; die übrigen bleiben explizit. Siehe [Vorschläge und Templates](suggestions.md).

## Sicherheit

NSE-Skripte sind ausführbarer Lua-Code. Der Standard-Pool beschränkt sie auf ungefährliche offizielle Skripte, aber `--scripts`, `--allow-risky` und `--run` bleiben explizite Aktionen. Prüfe immer Befehl und Umfang, bevor du etwas ausführst.

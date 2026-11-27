# Demos

## Einen Scan offline nachspielen

Übergib eine bekannte XML-Datei und sieh dir den Vorschlag an. Diese Demo ist reproduzierbar und erzeugt keinen Netzwerkverkehr.

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Die Datei `examples/quickstart-scan.xml` verwendet eine Adresse, die für Dokumentationszwecke reserviert ist.

## Ein persönliches Skript testen

Leg ein dokumentiertes NSE-Skript in `NSE_PERSONAL` ab und erzwinge es dann als Kandidaten:

```powershell
phronesis --xml scan.xml --scripts mon-script,http-title
```

Das Modell bekommt die Beschreibung des Skripts. Prüfe, ob es einen passenden Kandidaten wählt, oder `STOP`, wenn das Skript in diesem Zustand nichts beiträgt.

## Ein Labor scannen

```powershell
phronesis 192.0.2.10 -p 80,443
```

Ersetze die Adresse durch ein autorisiertes Laborziel. Füge `--run` nur hinzu, wenn du das vorgeschlagene Skript ausführen willst.

## Gut zu wissen

- Das Modell schlägt vor, Nmap führt aus.
- Ein Vorschlag kann falsch oder wenig hilfreich sein. Auch eine `STOP`-Antwort ist ein normales Ergebnis.
- Das Ziel und jedes ausgeführte Skript müssen im autorisierten Umfang liegen.
- Der Benchmark lief in einem kontrollierten Labor. Er garantiert nicht dasselbe Ergebnis auf einem echten Ziel.

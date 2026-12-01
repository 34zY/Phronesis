# Bereitstellung

## Einsatzmatrix

| Szenario | System und Software | Hardware |
|---|---|---|
| XML mit Phronesis analysieren | Windows, Linux oder macOS x64; mindestens Python 3.10 (getestet mit 3.11); PyTorch; Abhängigkeiten aus `requirements.txt`; Modellgewichte | Ausreichende CPU, GPU optional |
| Aktiver Scan unter Linux | Alles oben Genannte plus natives Nmap | Netzwerkverbindung zum autorisierten Ziel |
| Aktiver Scan unter Windows | Natives Nmap im PATH, oder WSL mit Nmap in der Distribution | Netzwerk vom Host oder aus WSL |
| GGUF bereitstellen | llama.cpp mit `--jinja` | CPU oder GPU, je nach llama.cpp-Build |

## Modell und Speicherplatz

- Safetensors: etwa 988 MB, wird vom Wrapper genutzt.
- GGUF Q8_0: etwa 506 MB, für llama.cpp.
- NSE-Bibliothek: etwa 25 MB, in `nse-library/`.
- Plane Platz für das Modell, den NSE-Katalog und die Scan-Ergebnisse ein.

Für die Analyse von XML brauchst du keine GPU. Der CPU-Benchmark der Vorgängerversion ergibt mit Safetensors einen Median von 7,4 s pro Entscheidung; die aktuelle Version wurde auf der CPU noch nicht neu gemessen. Der verfügbare Speicher muss für das Modell und den übergebenen Kontext reichen.

## Installation

Installiere PyTorch separat und danach die Projektabhängigkeiten:

```powershell
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
```

Das Modell liegt unter `ship/hf/`, mit `model/` als Ausweichort. Für einen anderen Ort nutzt du `--model-dir`. Die NSE-Bibliothek liegt in `nse-library/`; für ein anderes Bibliotheksverzeichnis nutzt du die Phronesis-Option `--datadir`.

## Bibliothek und NMAPDIR

Der Wrapper übergibt `NMAPDIR=nse-library/` an das Nmap, das das Skript ausführt. So findet Nmap die mitgelieferten Skripte und die `nselib`, behält aber seine installierten Datendateien. Gib stattdessen nicht die Nmap-eigene Option `--datadir` an: Sie würde auch die Datendateien von Nmap ersetzen, nicht nur die Skripte.

Unter Windows nutzt Phronesis das Nmap im PATH; läuft es über WSL, wird der Pfad in `/mnt/...` umgewandelt.

## Offline-Betrieb

Sobald das Modell vorhanden ist, braucht die Analyse von XML keinen Netzwerkzugriff. Sie startet kein Nmap und überträgt nichts an einen entfernten Dienst.

```powershell
phronesis --xml scan.xml --top 8
```

## Windows und WSL

Unter Windows nutzt der Wrapper das Nmap im PATH und weicht nur notfalls auf WSL aus. Ist das der Fall, installiere Nmap in der verwendeten WSL-Distribution und prüfe, ob sich die Pfade umwandeln lassen: Der Wrapper wandelt die Pfade von Modell und Skripten in `/mnt/...` um.

## Prüfung

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

oder, ohne den Befehl zu installieren:

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Dieser Befehl lädt das Modell, zeigt einen Vorschlag an und führt kein Skript aus.

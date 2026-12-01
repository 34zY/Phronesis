# Installation

Phronesis läuft lokal auf der CPU. Es erzeugt von sich aus keinen Netzwerkverkehr und kann bereits gesammeltes Nmap-XML analysieren.

## Voraussetzungen

| Einsatz | Was du brauchst |
|---|---|
| Vorhandenes XML analysieren | Mindestens Python 3.10 (getestet mit 3.11), PyTorch, die Projektabhängigkeiten, die Modellgewichte |
| Live-Scan starten | Alles oben Genannte, installiertes Nmap, ausdrückliche Autorisierung für das Ziel |
| Live-Scan unter Windows | Natives Nmap im PATH, oder WSL mit Nmap in der verwendeten Distribution |

Das Safetensors-Modell ist etwa 988 MB groß, das GGUF Q8_0 etwa 506 MB. Für die Analyse von XML brauchst du keine GPU. Der RAM muss für das Modell und den übergebenen Kontext reichen.

## Mindestkonfiguration

| Ressource | Minimum | Empfohlen |
|---|---|---|
| System | Windows 10, Linux oder macOS, 64 Bit | |
| Python | 3.10 | 3.11 |
| Prozessor | x86-64 oder ARM64 mit PyTorch-Unterstützung, 4 Kerne | 8 Kerne oder mehr |
| RAM, Safetensors (`phronesis`, `suggest`) | 6 GB | 8 GB |
| RAM, GGUF über `llama.cpp` | 2 GB | 4 GB |
| Festplatte | 3 GB: Safetensors-Gewichte, PyTorch für CPU, Abhängigkeiten und NSE-Bibliothek | 4 GB mit dem GGUF |
| GPU | keine | optional, CUDA |
| Nmap | nur für Live-Scans | |

Diese Zahlen stammen aus einer echten Messung. Auf der CPU lädt Phronesis die Gewichte in float32: Der Prozess belegt nach dem Laden 2,3 GB RAM, mit einer Spitze von 3,2 GB beim Bewerten eines Ports mit 14 Kandidaten. Der `llama.cpp`-Server für das GGUF kommt auf höchstens 650 MB. Testrechner ist ein Intel Core mit 8 Kernen und 16 Threads unter Windows 11, mit Python 3.11 und PyTorch 2.6. Die Bewertung dauert im Median 1,7 bis 2,6 s pro Port bei 3 bis 5 Kandidaten und etwa 6,8 s bei 14 Kandidaten. Ein langsamerer Prozessor verlängert diese Zeiten, ändert aber nichts an den Ergebnissen.

!!! note "PyTorch wird separat installiert"
    `requirements.txt` legt PyTorch nicht fest, damit eine bestehende CUDA-Installation nicht kaputtgeht. Installiere die passende Version für deinen Rechner über den [offiziellen PyTorch-Selektor](https://pytorch.org/get-started/locally/) und danach den Rest.

!!! tip "PyTorch ohne GPU"
    Unter Linux lädt `pip install torch` standardmäßig eine große CUDA-Version herunter. Nur für CPU: `pip install torch --index-url https://download.pytorch.org/whl/cpu`. Unter Windows passt das Standard-Wheel für die CPU.

## Code holen

```bash
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
```

Die Gewichte liegen nicht im Git-Repository. Lade sie von Hugging Face nach `ship/hf` herunter, wo Phronesis standardmäßig danach sucht:

```bash
python -m pip install huggingface_hub
hf download 34zY/Phronesis --local-dir ship/hf
```

## Paket installieren

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

=== "Linux und macOS"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

Die Installation legt den Befehl `phronesis` an. Du kannst das Skript auch direkt mit `python nmap_select.py` starten.

## Wo die Dateien liegen

| Element | Ort |
|---|---|
| Safetensors-Gewichte, Tokenizer und Chat-Template | `ship/hf/` |
| Alternative Gewichte | `model/`, wird genutzt, wenn `ship/hf/` fehlt |
| Mitgelieferte NSE-Bibliothek | `nse-library/` |
| Beispiel-Scan für den Offline-Betrieb | `examples/quickstart-scan.xml` |

!!! tip "Modell an einem anderen Ort auf der Festplatte"
    `--model-dir chemin/vers/le/dossier` zeigt auf einen beliebigen Ordner mit `model.safetensors`, `tokenizer.json` und `chat_template.jinja`. Die Modellkarte [:simple-huggingface: 34zY/Phronesis](https://huggingface.co/34zY/Phronesis) ist noch privat: Zugang bekommst du über das [:fontawesome-brands-github: Phronesis-Repository auf GitHub](https://github.com/34zY/Phronesis).

## Installation prüfen

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Das Modell lädt, wählt ein Skript oder `STOP` und zeigt dann den passenden Nmap-Befehl an, ohne ihn auszuführen. Dieser Befehl erzeugt keinen Verkehr. Nach dem Laden des Modells dauert die Bewertung auf der CPU im Median 1,7 bis 2,6 s pro Port bei 3 bis 5 Kandidaten und etwa 6,8 s bei 14 Kandidaten.

So prüfst du die NSE-Bibliothek und ihren Zustand:

```powershell
phronesis --catalog
phronesis update-db --check
```

`--catalog` listet die verfügbaren Skripte. `update-db --check` prüft die Integrität der lokalen Bibliothek (Hashes und Manifest), ohne die Registry zu lesen und ohne etwas zu ändern.

## Häufige Probleme

| Symptom | Wahrscheinliche Ursache | Lösung |
|---|---|---|
| `modèle Phronesis introuvable` | Ordner `ship/hf/` fehlt oder ist unvollständig | `--model-dir` auf einen Ordner mit den Gewichten setzen |
| `phronesis` nach der Installation unbekannt | Virtuelle Umgebung nicht aktiviert | `.venv` erneut aktivieren oder `python nmap_select.py` starten |
| Nmap unter Windows nicht gefunden | Nmap ist weder im PATH noch in WSL | Nmap installieren oder das bereits gesammelte XML übergeben |
| Analyse sehr langsam | Ausführung auf der CPU, mehrere Ports | `--top` verringern oder eine GPU mit `--device cuda` nutzen |
| CUDA-Fehler beim Laden | PyTorch ohne CUDA installiert | PyTorch mit der passenden CUDA-Version neu installieren |

## Nächste Schritte

- [Schnellstart](quickstart.md) für eine erste Entscheidung.
- [Verwendung](guide/utilisation.md) für Optionen und Ausgabeformate.
- [NSE-Bibliothek](guide/bibliotheque-nse.md), um Skripte hinzuzufügen und die Datenbank zu aktualisieren.

Code und Issue-Tracking findest du im [:fontawesome-brands-github: Phronesis-Repository auf GitHub](https://github.com/34zY/Phronesis). Die Modellkarte liegt auf [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).

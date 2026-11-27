# Funktionsweise

## Der Weg einer Entscheidung

1. Der Wrapper liest eine vorhandene Nmap-XML-Datei oder startet eine einfache Erkundung, wenn du ein Ziel angibst.
2. Er extrahiert die offenen Ports, die erkannten Dienste, die bereits gesammelten Ergebnisse und die Kandidatenskripte aus `nse-library/`.
3. Er schickt dem Modell den bekannten Zustand und die Kandidatenliste.
4. Er prüft, ob die Antwort eine ID aus der Liste ist, oder `STOP`.
5. Er zeigt den passenden Nmap-Befehl an. Ausgeführt wird er nur, wenn `--run` angegeben ist.

Das Modell wählt eine Aktion aus den Kandidaten. Es wählt weder das Ziel noch die Autorisierung noch das Risikoniveau. Es liefert **eine Entscheidung pro Port**, kein Ranking der gesamten Bibliothek. Die vollständige Liste der Skripte bekommst du mit `phronesis --catalog`.

## Eingabe des Modells

Die Nachricht besteht aus drei Teilen:

- `state`: Host, Port, Dienst sowie bekannte und ungewisse Befunde.
- `candidates`: die vorgeschlagenen Skripte mit ihrer ID und Beschreibung.
- `stop`: die Sonderaktion, die gewählt wird, wenn sich keine Aktion lohnt.

Die erwartete Antwort ist ein einzelnes JSON-Objekt, zum Beispiel `{"action":"ssl-cert"}` oder `{"action":"STOP"}`.

## Aufgabe des Wrappers

`nmap_select.py` bereitet die Kandidaten vor, ruft das Modell auf, validiert die Antwort und baut den Nmap-Befehl. Die Entscheidung über die Ausführung, den Umfang und die Schutzmechanismen für Ziele und IDs bleibt bei ihm.

Das Modell startet keine Scans und hat keinen Netzwerkzugriff.

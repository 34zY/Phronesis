# Sicherheit und Umfang

## Ausführung im Netzwerk

Standardmäßig werden nur Vorschläge angezeigt. Ein Ziel ohne XML löst trotzdem einen einfachen `-sV`-Scan aus. `--run` startet zusätzlich die empfohlenen Skripte. Diese Skripte können mit dem Ziel kommunizieren und Effekte haben, die von ihrer Implementierung abhängen.

Nutze das Projekt nur auf Systemen und in Adressbereichen, für die du eine ausdrückliche Autorisierung hast. Prüfe das NSE-Skript, seine Argumente und den endgültigen Befehl vor jeder aktiven Ausführung.

## Eingaben und Vertrauen

- Erzwungene NSE-IDs und Ziele werden validiert, bevor sie in einem Befehl landen.
- XML-Importe sind in der Größe begrenzt und lehnen Entity-Deklarationen ab.
- `.nse`-Dateien werden als Text gelesen. Der Katalog bescheinigt nicht, dass sie harmlos sind.
- Skriptbeschreibungen sind nicht vertrauenswürdige Daten. Leg dort keine Geheimnisse ab.
- Die Ausgaben des Modells können falsch sein. Sie sind keine Freigabe zur Ausführung.

## Templates und persönliche Skripte

Templates sind Datendateien ohne Code. Sie können kein Skript hinzufügen, das die Sicherheitsfilter ablehnen.

Persönliche Skripte sind ungeprüfter Lua-Code. Sie werden als `personal` und `unreviewed` markiert, vor der Ausführung gehasht und nur dann automatisch einbezogen, wenn sie dokumentiert und sicher sind.

`phronesis update-db` führt kein Skript aus. Es prüft die Hashes, sichert die alte Bibliothek und kann ein Rollback durchführen. Eine kompromittierte Quelle bleibt möglich: Die gepinnte Registry schützt die Integrität, nicht die Authentizität.

## Datenschutz

Die Analyse des XML, die Vorbereitung der Kandidaten und die Inferenz laufen lokal. Kein persönliches Skript wird an einen entfernten Dienst gesendet.

Logs und Artefakte können sensible Scan-Ergebnisse enthalten. Prüfe ihren Inhalt, bevor du sie weitergibst.

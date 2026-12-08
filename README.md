# EntryNav2 / ZGW: offenes Diagnose- und Netzwerklabor

**Forschungsstand:** [Ein präpariertes USB-Mediencover führte im isolierten QEMU-Labor zu Root-Codeausführung und Root-SSH](FINDINGS.md). Am Fahrzeug ist dieser Erfolg nicht nachgewiesen. Der Bericht legt die Beobachtungen und Grenzen offen, damit andere Forschende sie unabhängig prüfen können.

Dieses Repository enthält zwei voneinander getrennte Python-Werkzeuge für die Forschung am eigenen BMW/MINI-Fahrzeug:

- `zgw_lab.py` ist ein **synthetisches** TCP-Gateway auf `127.0.0.1`. Es führt keine BMW-Firmware aus und beschreibt kein verifiziertes Verhalten eines realen ZGW.
- `hu_ssh.py` liest über HSFZ zwei feste Diagnosekennungen der HU oder prüft das SSH-Banner eines ausdrücklich angegebenen Endpunkts. Es aktiviert keinen Dienst, meldet sich nicht an, schreibt keine Codierung und scannt keine Ziele automatisch.

Python 3 genügt; zusätzliche Pakete sind nicht erforderlich.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Die Tests verwenden künstliche Antworten und einen lokalen Echo-Dienst. Sie benötigen kein Fahrzeug.

## Synthetisches Gateway

```sh
python3 zgw_lab.py
python3 zgw_lab.py --allow-ssh --upstream-port 2222
```

Das Modell lauscht nur auf IPv4-Loopback, standardmäßig Port 12222. Im ersten Modus schließt es Verbindungen; im zweiten leitet es sie an einen bereits vorhandenen Dienst auf `127.0.0.1:2222` weiter. Es startet selbst keinen SSH-Server.

## Lesende HU-Diagnose

Zuerst ohne Netzwerkzugriff prüfen, welche Anfragen geplant sind:

```sh
python3 hu_ssh.py inspect --gateway 192.0.2.10 --source 192.0.2.20 --dry-run
```

Die Adressen stammen aus dem reservierten Dokumentationsbereich und müssen vor einer eigenen Messung an die tatsächliche ENET-Konfiguration angepasst werden. `inspect` sendet ausschließlich ReadDataByIdentifier für `F101` und `172A` an HU-Adresse `0x63`. Das IP-Layout von `172A` ist für EntryEvo unbestätigt. JSON-Ausgaben können fahrzeugspezifische Informationen enthalten und gehören nicht in öffentliche Issues.

## Mitarbeit

Beiträge zu Protokolltests, Dokumentation und dem synthetischen Modell sind willkommen. Bitte nur eigene oder zur Weitergabe freigegebene Daten einreichen. Keine Firmware, Zugangsdaten oder Fahrzeugkennungen in Issues oder Pull Requests posten. Für eigene fahrzeugbezogene Sicherheitsfunde bietet BMW das [Automotive-Programm](https://www.bmwgroup.com/en/general/Security.html) an.

Eigener Code und eigene Texte in diesem Repository stehen unter der [MIT-Lizenz](LICENSE).

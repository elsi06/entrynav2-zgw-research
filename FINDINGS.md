# Präpariertes Mediencover: Root-Codeausführung im EntryNav2-Labor

Stand: 8. Dezember 2026. Diese Untersuchung betrifft eine eigene BMW/MINI-Head-Unit und eine isolierte QEMU-Kopie der EntryNav2-Software `SWFL 00003BB8 / 002.176.001`. Es wurde keine Root-Codeausführung am Fahrzeug nachgewiesen.

## Beobachtung

Ein speziell präpariertes PNG als Coverbild einer MP3-Datei erreichte über den normalen USB-Medienpfad den originalen Bilddekoder der HMI. In einer Laborserie führte die untersuchte Variante in fünf von sieben Läufen Root-Code aus; in zwei Läufen stürzte die HMI ohne Root-Erfolg ab. Diese Quote ist keine Schätzung für das Fahrzeug.

Zwei weitere frische QEMU-Boots verbanden den natürlichen Medienweg mit der Originalkonfiguration für SSH und Firewall. In beiden Läufen wurde Root-Codeausführung beobachtet, danach die flüchtige Freigabe für TCP/22 und ein erfolgreicher Root-SSH-Login über ein ausschließlich virtuelles Netz. Die HMI wurde nach dem Lauf manuell neu gestartet. Ein getrennter Boot mit Produkt-systemd bestätigte den Original-SSH-Socket nach Firewall-Freigabe; beide Aufbauten wurden nicht in einem einzigen Lauf kombiniert.

## Was der Laboraufbau verändert

Der Gast verwendet einen Ersatzkernel und Shims für fehlende QEMU-Geräte und Grafikfunktionen. Im natürlichen USB-Lauf wurden Original-Medienprozesse sowie der Original-SSH-Dienst manuell gestartet. Die HMI hatte weder eine Decoder- noch eine Allokationssonde geladen. Die Speicherbelegung, das Timing und der Bootablauf der Fahrzeug-HU können abweichen.

## Fahrzeugbeobachtung

Bei einem Test am eigenen Fahrzeug wurden ein Cover und später ein generisches USB-Symbol angezeigt. Nach einem HU-Neustart endeten TCP/22-Prüfungen in Timeouts. Ein flüchtiger Erfolg vor dem Neustart ist damit weder belegt noch ausgeschlossen. Ein verlässlicher Rückweg nach einem HMI-Absturz ist am Fahrzeug nicht bestätigt.

## Offene Forschungsfragen

- Unter welchen Bedingungen wird das Cover auf einer serienmäßigen HU dekodiert, und wie unterscheidet sich deren Speicherbelegung vom Labor?
- Wie zuverlässig ist die beobachtete Root-Codeausführung über verschiedene Softwarestände und Boots?
- Wie verhält sich der produktive ResetManager bei einem HMI-Absturz?
- Welche Messungen lassen sich rein lesend und ohne Änderungen an Codierung oder Firmware durchführen?

Der öffentliche Stand enthält absichtlich keine präparierten Coverdateien, Payload-Generatoren, proprietären Firmwaredateien, Passwörter oder Fahrzeugkennungen. Der Bericht dient der unabhängigen Einordnung der Laborbelege und ist keine Anleitung für den Fahrzeugeinsatz.

# Datensicherungskonzept Muster-Wartungsportal 4

Muster IT-Service GmbH – fiktives Beispieldokument, Version 1.0, Stand 2026-11

Geltungsbereich: Sicherung und Wiederherstellung der Kundendaten des Wartungsportals im Managed Service. Verantwortlich: Leitung Betrieb. Überprüfung jährlich.

## 1 Zu sichernde Daten

| Daten | Ort | Änderungsrate |
|---|---|---|
| Datenbank (Aufträge, Konten, Mandanten) | SQLite-Datei `wartungsportal.db` auf dem Datenbank-Volume | laufend, wenige MB pro Tag |
| Anhänge | Verzeichnis `/var/lib/wartungsportal/uploads` | laufend, bis zu einige GB pro Tag |
| Konfiguration | nginx-Konfiguration, TLS-Zertifikate, Umgebungsvariablen des Containers | selten, versioniert im Konfigurations-Repository |

Die Container-Images selbst werden nicht gesichert; sie liegen versioniert und signiert in der Registry.

## 2 Sicherungsverfahren

- **Täglich um 02:00 Uhr** eine Vollsicherung der Datenbank (konsistente Kopie mit dem SQLite-Befehl `.backup`) und eine inkrementelle Sicherung der Anhänge.
- **Wöchentlich** (Sonntag) eine Vollsicherung der Anhänge.
- Die Sicherungen werden mit AES-256 verschlüsselt, bevor sie den Host verlassen. Der Schlüssel liegt im Tresor der Leitung Betrieb und in Kopie beim ISB.
- Ziel ist ein Sicherungsspeicher in einem zweiten Brandabschnitt des Rechenzentrums; eine Kopie der Wochensicherung geht zusätzlich auf einen unveränderbaren Objektspeicher (WORM, Aufbewahrungssperre 35 Tage).

Damit beträgt der maximale Datenverlust bei einem Totalausfall **bis zu 24 Stunden**.

## 3 Aufbewahrung

| Sicherung | Aufbewahrung |
|---|---|
| tägliche Sicherungen | 14 Tage |
| wöchentliche Sicherungen | 8 Wochen |
| Monatssicherung (erste Wochensicherung des Monats) | 12 Monate |

Nach Vertragsende werden die Sicherungen eines Kunden nach Ablauf der Aufbewahrungsfristen gelöscht; der Kunde erhält auf Wunsch vorher einen Export.

## 4 Überwachung

Der Erfolg jeder Sicherung wird um 06:00 Uhr geprüft (siehe Betriebs- und Notfallhandbuch, Kapitel 3). Eine fehlgeschlagene Sicherung wird am selben Arbeitstag wiederholt.

## 5 Wiederherstellung

1. Sicherung auswählen (Stand vor dem Schadensereignis) und auf den Ziel-Host übertragen.
2. Entschlüsseln, Datenbankdatei und Anhänge auf die Volumes zurückspielen.
3. Integrität prüfen: `PRAGMA integrity_check` der Datenbank; Stichprobe, dass zu jedem Anhang in der Datenbank eine Datei existiert.
4. Portal starten und Funktionstest nach Wiederanlaufplan durchführen.

Die Wiederherstellung einer Kundeninstanz dauert nach Schätzung des Betriebs etwa 3 Stunden.

## 6 Wiederherstellungstests

Die Wiederherstellung wird **jährlich** für eine ausgewählte Kundeninstanz in einer getrennten Testumgebung geprüft und protokolliert (Dauer, Ergebnis der Integritätsprüfung, Abweichungen).

| Datum | Kundeninstanz | Dauer | Ergebnis |
|---|---|---|---|
| – | – | – | noch kein Test durchgeführt |

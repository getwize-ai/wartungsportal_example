# Patch- und Schwachstellenmanagement Muster-Wartungsportal 4

Muster IT-Service GmbH – fiktives Beispieldokument, Version 1.2, Stand 2026-11

Geltungsbereich: Schwachstellen im Produkt Muster-Wartungsportal 4 und in seinen Abhängigkeiten (Python-Pakete, Container-Basis-Images, nginx, ClamAV) sowie das Einspielen von Updates im Managed Service. Verantwortlich: Produktmanagement (Product Security), Leitung Betrieb für das Einspielen.

## 1 Unterstützungszeitraum

Für jede Hauptversion des Wartungsportals stellen wir Sicherheitsupdates für mindestens **fünf Jahre** nach ihrem Erscheinen bereit. Das Ende des Unterstützungszeitraums kündigen wir zwölf Monate vorher in den Release Notes an.

## 2 Quellen für Schwachstellen

- Sicherheitsmeldungen der eingesetzten Komponenten (Python-Pakete über die GitHub Advisory Database, Debian Security Tracker für die Basis-Images, nginx und ClamAV)
- Meldungen von Kunden und Sicherheitsforschenden an `security@muster-it-service.example` (Coordinated Vulnerability Disclosure, Antwort innerhalb von 3 Arbeitstagen)
- Eigene Tests: automatisierte Tests bei jedem Commit, ein externer Penetrationstest je Hauptversion

## 3 Software-Stückliste (SBOM)

Für jedes Release erzeugt die CI-Pipeline eine Software-Stückliste im Format CycloneDX und legt sie dem Release bei. Neue Schwachstellenmeldungen werden täglich automatisch gegen die SBOMs aller unterstützten Versionen abgeglichen.

## 4 Bewertung und Fristen

Jede Meldung wird innerhalb von 2 Arbeitstagen nach CVSS 3.1 bewertet, unter Berücksichtigung der Ausnutzbarkeit im Portal.

| Schweregrad | CVSS | Korrektur bereitgestellt innerhalb von |
|---|---|---|
| kritisch | 9,0 – 10,0 | **7 Tagen** |
| hoch | 7,0 – 8,9 | 30 Tagen |
| mittel | 4,0 – 6,9 | 90 Tagen |
| niedrig | 0,1 – 3,9 | mit dem nächsten regulären Release |

Wird eine Schwachstelle bereits aktiv ausgenutzt, informieren wir die Kunden zusätzlich innerhalb von 24 Stunden mit einer Empfehlung zur Abhilfe.

## 5 Bereitstellung

- Updates erscheinen als signiertes Container-Image; die SHA-256-Prüfsumme und die Signatur stehen in den Release Notes. Kunden prüfen die Signatur vor dem Einspielen (Anleitung im Administrationshandbuch, Kapitel 7).
- Das Portal zeigt verfügbare Updates im Administrationsbereich an. Eine automatische Installation gibt es nicht; eingespielt wird von der Administration des Kunden bzw. im Managed Service vom Betrieb.
- Jede Korrektur wird vor der Freigabe in der Staging-Umgebung getestet (automatisierte Tests, Upload- und Anmeldetest).

## 6 Einspielen im Managed Service

| Schweregrad | eingespielt innerhalb von |
|---|---|
| kritisch | 2 Tagen nach Bereitstellung, notfalls außerhalb des Wartungsfensters |
| hoch | 14 Tagen, im Wartungsfenster |
| mittel und niedrig | im nächsten Wartungsfenster nach Freigabe durch den Kunden |

Betriebssystem-Updates des Hosts werden automatisch installiert (siehe Betriebs- und Notfallhandbuch, Kapitel 5). ClamAV-Signaturen aktualisieren sich stündlich.

## 7 Nachweise

Jede Schwachstelle wird als Ticket mit Bewertung, Entscheidung, Korrektur-Version und Datum des Einspielens geführt. Der ISB berichtet der Geschäftsführung vierteljährlich über offene Schwachstellen und Fristüberschreitungen.

# Sicherheitskonzept Muster-Wartungsportal 4

Muster IT-Service GmbH – fiktives Beispieldokument, Version 1.3, Stand 2026-11

Geltungsbereich: das Produkt Muster-Wartungsportal 4 (Version 4.2) und sein Betrieb als Managed Service durch die Muster IT-Service GmbH. Kunden, die das Portal selbst betreiben, verwenden Kapitel 4 und 5 als Vorlage für ihr eigenes Konzept.

Verantwortlich: Informationssicherheitsbeauftragter (ISB) der Muster IT-Service GmbH. Freigabe durch die Geschäftsführung. Überprüfung jährlich und nach jeder Hauptversion.

Mitgeltende Dokumente: Administrationshandbuch Wartungsportal, Betriebs- und Notfallhandbuch, Rollen- und Berechtigungskonzept, Patch- und Schwachstellenmanagement, Datensicherungskonzept.

## 1 Strukturanalyse

Das Wartungsportal ist eine Webanwendung für die Planung von Wartungsaufträgen in Industriebetrieben. Es besteht aus folgenden Zielobjekten:

| Kürzel | Zielobjekt | Beschreibung |
|---|---|---|
| A1 | Anwendung Wartungsportal | Python-Anwendung (FastAPI) im Container `portal`, Port 8000, nur intern erreichbar |
| A2 | Datenbank | SQLite-Datei `wartungsportal.db` auf einem persistenten Volume |
| A3 | Ablage für Anhänge | Verzeichnis `/var/lib/wartungsportal/uploads` auf einem eigenen Volume, außerhalb des Anwendungsverzeichnisses |
| A4 | Virenscanner | ClamAV-Daemon (clamd) im Container `clamav`, Port 3310, nur intern erreichbar |
| S1 | TLS-Terminierung | nginx im Container `proxy`, einziger von außen erreichbarer Dienst (Ports 80 und 443) |
| S2 | Container-Host | Linux-Server im Rechenzentrum der Muster IT-Service GmbH (Managed Service) bzw. beim Kunden |
| N1 | Netz | Internes Container-Netz zwischen S1, A1 und A4; Verbindung der Nutzenden über das Internet oder das Werksnetz des Kunden |

Datenflüsse: Nutzende → S1 (HTTPS) → A1 (HTTP im internen Netz) → A2/A3. A1 → A4 für jede hochgeladene Datei. Weitere Schnittstellen gibt es nicht; das Portal ruft keine externen Dienste auf und bietet keine API für Dritte an.

Verarbeitete Informationen: Wartungsaufträge (Titel, Termine), Anhänge (Prüfprotokolle, Fotos, Pläne), Benutzerkonten (Benutzername, Passwort-Hash, TOTP-Geheimnis, Rolle). Personenbezogen sind nur die Benutzerkonten.

## 2 Schutzbedarfsfeststellung

| Zielobjekt | Vertraulichkeit | Integrität | Verfügbarkeit | Begründung |
|---|---|---|---|---|
| A1 Anwendung | hoch | hoch | normal | Mandantentrennung muss halten; ein Ausfall von einem Arbeitstag ist tolerierbar |
| A2 Datenbank | hoch | hoch | normal | Aufträge mehrerer Mandanten in einer Datei; Kontodaten |
| A3 Anhänge | hoch | hoch | normal | Prüfprotokolle sind Nachweise gegenüber Behörden und Versicherern |
| A4 Virenscanner | normal | hoch | normal | ohne Scanner werden keine Uploads angenommen (fail closed) |
| S1 TLS-Terminierung | hoch | hoch | normal | Schutz aller Zugangsdaten auf dem Transportweg |
| S2 Container-Host | hoch | hoch | normal | Maximumprinzip über A1 bis A4 |

Gesamtschutzbedarf: **hoch** für Vertraulichkeit und Integrität, **normal** für Verfügbarkeit. Die Modellierung nach Grundschutz++ erfolgt deshalb mit dem Schutzbedarf „erhöht“.

## 3 Modellierung und Auswahl der Anforderungen

Modelliert wird nach dem Grundschutz++-Kompendium mit den Anforderungen, die das BSI als „Produktbeschreibung“ kennzeichnet. Zuordnung der Zielobjekte:

- Entwicklung für Anwendungen (DEV): A1
- Konfiguration für Anwendungen und Webanwendungen (KONF.6, KONF.11, KONF.12, KONF.14, KONF.15): A1, S1
- Konfiguration für Webserver (KONF.6.8 bis KONF.6.11): S1
- Konfiguration für IT-Systeme (KONF.2 bis KONF.9): S2
- Berechtigung (BER): A1

Nicht modelliert werden Anforderungen an Zielobjekte, die das Portal nicht enthält: Webbrowser, Mobile Endgeräte, E-Mail, Interpersonelle Kommunikation, TK- und VK-Anwendungen, DNS-Server, Verzeichnisdienste, Faxanwendungen, Office-Anwendungen, Dateiserver und Virtualisierungslösungen. Diese Anforderungen sind für das Produkt **nicht anwendbar**; für den Webbrowser der Nutzenden ist der Kunde verantwortlich.

## 4 Umgesetzte Maßnahmen (Auszug)

**Entwicklung.** Passwörter werden mit Argon2id gehasht. Bei der Installation entsteht ein zufälliges Initialpasswort, das bei der ersten Anmeldung geändert werden muss; weitere Default-Zugangsdaten gibt es nicht. Alle Datenbankzugriffe verwenden parametrisierte Abfragen, sodass Eingaben nicht als SQL ausgeführt werden. Eingaben werden serverseitig validiert; Ausgaben erfolgen ausschließlich als JSON. Sitzungs-Token sind zufällig (256 Bit) und laufen nach 30 Minuten Inaktivität ab; eine wiederholte Übermittlung abgelaufener Token wird abgelehnt.

**Fehlerbehandlung.** Unerwartete Fehler werden zentral abgefangen. Die Antwort an den Browser enthält keine internen Details wie Stacktraces oder Datenbankmeldungen.

**Authentifizierung.** Benutzername und Passwort (mindestens 12 Zeichen), optional ein zweiter Faktor (TOTP) je Mandant. Nach fünf Fehlversuchen wird das Konto für 15 Minuten gesperrt. Mehrere gleichzeitige Sitzungen eines Kontos sind erlaubt.

**Mandantentrennung.** Jede Abfrage ist auf den Mandanten des angemeldeten Kontos beschränkt; mandantenübergreifende Abfragen sind auch für Administratoren nicht möglich.

**Uploads.** Anhänge sind auf 25 MB je Datei und die Typen PDF, PNG und JPEG begrenzt. Der Dateiinhalt wird gegen den angegebenen Typ geprüft und jede Datei vor dem Speichern von ClamAV gescannt. Dateien werden unter einem zufälligen Namen ohne Endung außerhalb des Anwendungsverzeichnisses abgelegt und nie ausgeführt.

**Transport.** Nur TLS 1.2 und 1.3 mit Cipher-Suites mit Forward Secrecy; HTTP wird auf HTTPS umgeleitet. Das Portal setzt HSTS (ein Jahr), Content-Security-Policy, X-Frame-Options, X-Content-Type-Options und Referrer-Policy. Das Sitzungscookie trägt Secure, HttpOnly und SameSite=Strict.

**Betrieb.** Siehe Betriebs- und Notfallhandbuch, Datensicherungskonzept und Patch- und Schwachstellenmanagement.

## 5 Risikoanalyse und Restrisiken

| Nr. | Risiko | Bewertung | Behandlung |
|---|---|---|---|
| R1 | Zweiter Faktor im Auslieferungszustand aus | mittel | akzeptiert; Kunden werden im Administrationshandbuch und beim Onboarding aufgefordert, ihn einzuschalten |
| R2 | Keine automatische Installation von Updates | mittel | akzeptiert; Updates werden im Administrationsbereich angezeigt. Korrekturen für kritische Schwachstellen (CVSS ab 9,0) stellen wir innerhalb von 30 Tagen bereit |
| R3 | SQLite ohne eigene Verschlüsselung | niedrig | Volumes des Hosts sind verschlüsselt (LUKS), siehe Betriebs- und Notfallhandbuch |
| R4 | Kein Schutz gegen Überlastung auf Anwendungsebene (Rate Limiting nur bei Anmeldung) | mittel | akzeptiert; nginx begrenzt Verbindungen je Client-IP |
| R5 | Mehrere gleichzeitige Sitzungen eines Kontos | niedrig | akzeptiert; Sitzungen laufen nach 30 Minuten Inaktivität ab |

Die Restrisiken wurden von der Geschäftsführung am 2026-11-14 akzeptiert.

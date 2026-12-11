# Betriebs- und Notfallhandbuch Muster-Wartungsportal 4

Muster IT-Service GmbH – fiktives Beispieldokument, Version 2.0, Stand 2026-11

Geltungsbereich: Betrieb des Wartungsportals als Managed Service im Rechenzentrum der Muster IT-Service GmbH. Verantwortlich: Leitung Betrieb. Überprüfung jährlich und nach jedem Notfall.

## 1 Betriebsumgebung

Das Portal läuft auf je einem dedizierten Container-Host pro Kunde (Linux, aktuelle LTS-Version). Auf dem Host laufen ausschließlich die drei Container `proxy` (nginx), `portal` (Anwendung) und `clamav` (Virenscanner).

- Der Host startet mit UEFI Secure Boot; das BIOS/UEFI ist mit einem Passwort geschützt, das nur der Betrieb kennt.
- Alle Datenträger des Hosts sind mit LUKS verschlüsselt; der Schlüssel liegt im TPM des Servers.
- USB-Schnittstellen sind im UEFI deaktiviert; Wechselmedien werden nicht eingebunden.
- Die Zeit wird über NTP von den beiden internen Zeitservern des Rechenzentrums bezogen; andere Zeitquellen sind gesperrt.
- DNS-Anfragen des Hosts gehen ausschließlich an die internen Resolver des Rechenzentrums.
- Die Container laufen als nicht privilegierter Benutzer, mit schreibgeschütztem Root-Dateisystem und ohne zusätzliche Linux-Capabilities. Nur die Volumes für Datenbank und Anhänge sind beschreibbar.
- Speicherplatz für Anhänge ist je Kunde auf ein Volume von 200 GB begrenzt; CPU und Arbeitsspeicher je Container sind über cgroups begrenzt (portal: 2 CPU, 2 GB).

## 2 Netz und Schnittstellen

- Von außen erreichbar sind nur Port 443 (HTTPS) und Port 80 (Umleitung auf HTTPS) des Containers `proxy`.
- Ausgehende Verbindungen sind per Host-Firewall gesperrt; erlaubt sind nur NTP, DNS zu den internen Resolvern und HTTPS zum Signatur-Mirror von ClamAV.
- Administrativer Zugang zum Host nur per SSH mit Schlüssel aus dem Verwaltungsnetz über den Jump-Host; Passwort-Anmeldung ist abgeschaltet. Fernwartung durch Dritte findet nicht statt.
- nginx liefert keine Verzeichnislisten aus und gibt keine Quelldateien heraus; Anfragen werden an die Anwendung weitergeleitet, die nur ihre definierten Endpunkte beantwortet.
- nginx begrenzt Verbindungen je Client-IP (20 gleichzeitige Verbindungen) und bricht Anfragen nach 60 Sekunden Inaktivität ab.

## 3 Überwachung (Monitoring)

| Prüfung | Intervall | Schwelle | Alarm an |
|---|---|---|---|
| HTTPS-Erreichbarkeit der Anmeldeseite | 1 Minute | 3 Fehlschläge in Folge | Bereitschaft (Telefon) |
| Gültigkeit des TLS-Zertifikats | täglich | weniger als 21 Tage | Betrieb (Ticket) |
| Belegung der Volumes | 5 Minuten | über 85 % | Betrieb (Ticket) |
| clamd erreichbar und Signaturen aktuell | 15 Minuten | Signaturen älter als 24 Stunden | Betrieb (Ticket) |
| Erfolg der nächtlichen Sicherung | täglich 06:00 | Sicherung fehlgeschlagen | Betrieb (Ticket) |

Die ClamAV-Signaturen werden von `freshclam` stündlich automatisch aktualisiert. Ein wöchentlicher Test mit der EICAR-Testdatei prüft, dass der Scanner Schadcode erkennt; das Ergebnis wird im Betriebsprotokoll vermerkt. Findet der Scanner Schadcode in einem Upload, wird die Datei abgelehnt, und der Betrieb erhält eine Meldung.

## 4 Protokollierung

- Das Portal protokolliert sicherheitsrelevante Ereignisse in einem Audit-Log: erfolgreiche und fehlgeschlagene Anmeldungen, Kontosperren, Passwortänderungen, Änderungen an Rollen und an den Sicherheitseinstellungen des Mandanten (zweiter Faktor).
- nginx protokolliert alle Zugriffe (ohne Query-Parameter).
- Die Protokolle werden an das zentrale Log-System des Rechenzentrums übertragen und dort 180 Tage aufbewahrt. Zugriff haben nur der Betrieb und der ISB.
- Fehlermeldungen an Nutzende enthalten keine internen Details; Details stehen nur im Protokoll.

## 5 Regelbetrieb

- Updates des Portals werden nach dem Prozess „Patch- und Schwachstellenmanagement“ eingespielt, in einem mit dem Kunden vereinbarten Wartungsfenster (Standard: dienstags 20:00 bis 22:00 Uhr).
- Das Betriebssystem des Hosts erhält Sicherheitsupdates automatisch (unattended-upgrades), Neustarts im Wartungsfenster.
- Änderungen am Host oder an der nginx-Konfiguration erfolgen nur über Tickets mit Vier-Augen-Freigabe.

## 6 Notfallmanagement

Ein Notfall liegt vor, wenn das Portal für einen Kunden länger als 4 Stunden nicht nutzbar ist, wenn Daten verloren oder verfälscht sind oder wenn ein Sicherheitsvorfall mit Zugriff Unbefugter auf Kundendaten vermutet wird.

**Wiederanlaufziele**

| Kennzahl | Ziel |
|---|---|
| RTO (maximale Ausfallzeit) | 8 Stunden |
| RPO (maximaler Datenverlust) | 4 Stunden |

**Alarmierung.** Die Bereitschaft bewertet den Alarm innerhalb von 30 Minuten und ruft bei einem Notfall die Leitung Betrieb und den ISB hinzu. Betroffene Kunden werden innerhalb von 4 Stunden informiert, bei einem Sicherheitsvorfall mit personenbezogenen Daten zusätzlich der Datenschutzbeauftragte.

**Wiederanlaufplan**

1. Ursache eingrenzen: Host, Container, Datenbank oder Anhänge.
2. Bei Ausfall des Hosts: Ersatz-Host aus der Vorlage aufsetzen (ca. 2 Stunden), Container-Images in der zuletzt freigegebenen Version starten.
3. Datenbank und Anhänge aus der letzten Sicherung wiederherstellen (siehe Datensicherungskonzept, Kapitel 5).
4. Funktion prüfen: Anmeldung, Auftragsliste, Upload einer Testdatei, EICAR-Test.
5. Kunden informieren, Notfall im Ticket dokumentieren, Nachbesprechung innerhalb von 10 Arbeitstagen.

**Sicherheitsvorfall.** Bei Verdacht auf Kompromittierung wird der Host vom Netz getrennt, ein Abbild der Datenträger für die Analyse gesichert und das Portal auf einem neuen Host aus einer Sicherung vor dem Vorfall wiederhergestellt. Alle Sitzungen werden ungültig, die Passwörter der betroffenen Konten zurückgesetzt.

**Übungen.** Der Wiederanlaufplan wird jährlich in einer Übung erprobt.

# Rollen- und Berechtigungskonzept Muster-Wartungsportal 4

Muster IT-Service GmbH – fiktives Beispieldokument, Version 1.1, Stand 2026-11

Geltungsbereich: Konten und Berechtigungen in der Anwendung Wartungsportal sowie die administrativen Zugänge des Betriebs. Verantwortlich: Produktmanagement (Anwendung) und Leitung Betrieb (Betriebszugänge).

## 1 Grundsätze

- **Minimalprinzip (Least Privilege).** Jedes Konto erhält nur die Rolle, die es für seine Aufgabe braucht. Neue Konten werden mit der Rolle „Leser“ angelegt, sofern der Antrag nichts anderes nennt.
- **Mandantentrennung.** Jedes Konto gehört zu genau einem Mandanten und sieht ausschließlich dessen Daten. Es gibt keine mandantenübergreifende Rolle, auch nicht für den Hersteller.
- **Personengebundene Konten.** Gemeinsam genutzte Konten sind nicht erlaubt. Das bei der Installation angelegte Konto `admin` wird nach der Einrichtung durch personengebundene Administratorkonten ersetzt.
- **Trennung von Aufgaben.** Wer Aufträge plant, verwaltet keine Konten; Administratoren verwalten Konten und Sicherheitseinstellungen ihres Mandanten.

## 2 Rollen in der Anwendung

| Rolle | Kennung | Darf | Darf nicht |
|---|---|---|---|
| Leser | `reader` | Aufträge und Anhänge des eigenen Mandanten ansehen und durchsuchen | Aufträge ändern, Anhänge hochladen, Konten oder Einstellungen ändern |
| Planer | `planner` | zusätzlich Aufträge anlegen und ändern, Anhänge hochladen | Konten, Rollen oder Sicherheitseinstellungen ändern |
| Administrator | `admin` | zusätzlich Konten anlegen, sperren und Rollen vergeben; zweiten Faktor für den Mandanten ein- und ausschalten | Daten anderer Mandanten sehen |
| Auditor | `auditor` | Aufträge, Anhänge und das Audit-Log des eigenen Mandanten nur lesen, für interne und externe Prüfungen | etwas ändern; das Konto ist auf 30 Tage befristet |

Privilegierte Funktionen (Konten, Rollen, Sicherheitseinstellungen) sind in der Anwendung ausschließlich der Rolle Administrator zugänglich; die Anwendung prüft die Rolle bei jeder Anfrage auf dem Server.

## 3 Anmeldung

- Passwort mit mindestens 12 Zeichen; Speicherung nur als Argon2id-Hash.
- Zweiter Faktor (TOTP): für Konten mit der Rolle Administrator verpflichtend, sobald der Mandant den zweiten Faktor eingeschaltet hat. Wir empfehlen jedem Kunden, ihn bei der Einrichtung einzuschalten.
- Sperre nach fünf Fehlversuchen für 15 Minuten.
- Sitzungen enden nach 30 Minuten Inaktivität.

## 4 Lebenszyklus von Konten

| Schritt | Wer | Wie |
|---|---|---|
| Beantragen | Vorgesetzte Person beim Kunden | Ticket mit Name, Mandant, Rolle und Begründung |
| Anlegen | Administrator des Mandanten | Konto mit der beantragten Rolle; Initialpasswort über einen getrennten Kanal |
| Ändern | Administrator des Mandanten | nur auf neuen Antrag |
| Entziehen | Administrator des Mandanten | am letzten Arbeitstag der Person, spätestens am nächsten Arbeitstag |
| Auditor-Konten | Administrator des Mandanten | laufen nach 30 Tagen automatisch ab |

## 5 Rezertifizierung

Die Administratoren jedes Mandanten prüfen **vierteljährlich** alle Konten und Rollen ihres Mandanten und bestätigen die Prüfung im Ticket. Konten, die seit 90 Tagen nicht angemeldet waren, werden gesperrt. Administratorkonten werden zusätzlich jährlich vom ISB des Kunden bestätigt.

## 6 Zugänge des Betriebs

- Der Betrieb der Muster IT-Service GmbH hat Zugang zum Container-Host (SSH mit Schlüssel über den Jump-Host), aber **kein** Konto in der Anwendung eines Kunden.
- Die SSH-Schlüssel sind personengebunden; die Liste der berechtigten Personen wird halbjährlich von der Leitung Betrieb rezertifiziert.
- Root-Rechte auf dem Host nur über `sudo` mit Protokollierung.

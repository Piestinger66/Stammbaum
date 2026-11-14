# Plan 13: GEDCOM-7.0-Import absichern (Entwurf 2026-11-14)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md).

**Ziel:** GEDCOM-7.0-Dateien (FamilySearch, seit 2021; aktuell 7.0.x) werden so vollständig
übernommen wie 5.5.1-Dateien heute. Grundsatz bleibt Plan 12: neuer Stammbaum, nichts geht still
verloren (Anmerkungen + Importbericht). **Nicht** Teil dieses Plans: Export als 7.0, GEDZIP
(`.gdz`, ZIP mit Mediendateien) – beides später.

**Ausgangslage (Praxistest mit den offiziellen Testdateien):** Kein Absturz, Personen und
Familien kommen an. Lücken:

| Befund | Beispiel (Testdatei) | Heute | Soll |
|---|---|---|---|
| `@VOID@` = „ausdrücklich kein Verweis“ | voidptr, maximal70 | als „Verweis ins Leere“ gemeldet | still übergehen |
| `@`-Regel geändert: nur ein `@@` **am Zeilenanfang** steht für `@` | escapes | jedes `@@` wird zu `@` | bei 7.0 nur am Anfang |
| Datum: Kalender als Wort (`GREGORIAN`, `JULIAN` …), `BCE`, `PHRASE` als Unterangabe | date | `GREGORIAN 1601` unlesbar, PHRASE fehlt | gregorianisch lesen; andere Kalender/BCE als Text in die Anmerkungen; PHRASE mit in die Anmerkung |
| `SNOTE` – geteilte Notiz (eigener Datensatz, Verweis von Personen/Ereignissen) | notes-1, maximal70 | als unbekannte Angabe | Text der Notiz in die Anmerkungen wie `NOTE` |
| `NO` – „Ereignis hat nicht stattgefunden“ (z. B. `NO MARR`) | maximal70 | Zeile „NO: MARR“ | „Keine Hochzeit“ (+ Zeitraum/Notiz) |
| `EXID` – externe Kennung (z. B. FamilySearch-ID) | maximal70 | Zeile „EXID: …“ | „Externe Kennung: … (Typ)“ in die Anmerkungen (**Nutzer 2026-11-14**) |
| `INIL` (HLT-Initiatorische Verordnung), `ASSO` mit `ROLE` an Ereignissen | maximal70 | Kürzel | deutsche Bezeichnung, „Bezugsperson: Name (Rolle)“ |
| `PHRASE` (Freitext zu Aufzählungswerten, z. B. `PEDI OTHER` + PHRASE, `HUSB` + PHRASE) | maximal70 | übergangen | in die Anmerkung bzw. Detailtext |
| `TRAN` (Übersetzung/Umschrift von Namen, Orten, Notizen) | maximal70 | übergangen | Namen: „Weiterer Name (Umschrift): …“; Notizen/Orte: Zusatz |
| `PLAC` + `MAP` (`LATI`/`LONG`) | maximal70 | übergangen | „Koordinaten: N48.37, E10.89“ im Detailtext |
| Technisches: `SDATE`, `CREA`, `UID`, `SCHMA`, `LANG`, `MIME`, `CROP`, `TITL` an Dateien | – | teils Zeilen | still übergehen (CREA/UID schon) |

**Testdaten:** Offizielle 7.0-Testdateien von FamilySearch
([GEDCOM.io/testfiles/gedcom70](https://github.com/FamilySearch/GEDCOM.io/tree/main/testfiles/gedcom70),
alle 23 `.ged`, ca. 125 KB) – nach Zustimmung des Nutzers (2026-11-14) geladen, **nur lokal** in
`testdata/gedcom70/` (Repo ohne Lizenzangabe, gitignored). Dazu eigene kleine Testfälle in den
Tests.

## Schritte

| # | Inhalt | Kontrollpunkt |
|---|---|---|
| 1 | Lesen: Version aus `HEAD.GEDC.VERS` (`GedcomFile.version`), `@@`-Regel je Version, `@VOID@` überall als „kein Verweis“ – **erledigt 2026-11-14** | Tests grün |
| 2 | Daten: Kalender-Wörter, `BCE`, `PHRASE` an DATE (in die Anmerkung) – **erledigt 2026-11-14** | Tests grün, date.ged ohne falsche Daten |
| 3 | Import: SNOTE, NO, EXID, INIL, ASSO+ROLE, PHRASE, TRAN, MAP, technische Tags – **erledigt 2026-11-14** | Tests grün |
| 4 | Prüfdateien-Test um `testdata/gedcom70/` erweitern + Praxistest (Berichte durchsehen) | Bericht durchsehen |
| 5 | Doku: Anleitung, design.md (Abschnitt 2 und „getestet mit“), README, ROADMAP | Nutzer liest gegen |

## Abweichungen

- **Schritt 2:** Uhrzeit (`TIME`) und Wortlaut (`PHRASE`) am Datum landen bei Feldern (Geburt,
  Tod, Hochzeit, Scheidung) als „Geburt: Uhrzeit 16:02, „am Nachmittag““ in den Anmerkungen,
  bei anderen Ereignissen hinter dem Datum („Taufe: JULIAN 3 MAY 1690 („Pfingstsonntag“)“).
  date.ged: 42 Daten gelesen, alle stimmig; die übrigen sind andere Kalender, v. Chr.,
  Erweiterungen oder verkehrt herum angegebene Zeiträume – bleiben als Originaltext.
- **Schritt 3:** Umgesetzt wie in der Tabelle. Zusätzlich:
  - FAMC-`STAT` (CHALLENGED/DISPROVEN/PROVEN) → „Verknüpfung zu den Eltern: angezweifelt /
    widerlegt / belegt“. Die Verknüpfung bleibt auch bei „widerlegt“ bestehen – die Anmerkung
    sagt es; löschen kann man sie von Hand.
  - `PHRASE` an HUSB/WIFE/CHIL einer Familie → „Angabe (mit …): Ehemann: …“ bei den Partnern.
  - Ereignis-Angaben PHON, EMAIL, FAX, WWW, RELI, TEMP, STAT kommen in den Detailtext;
    Alter der Partner bei Familienereignissen („Alter Ehemann: 25y“); bei Adoption „adoptiert
    vom Ehemann/von der Ehefrau/von beiden“.
  - Namen: Titel (NPFX) und Rufname (NICK) im Namenstext zählen nicht als Vornamen
    (maximal70: „Lt. Cmndr. Joseph "John" /de Allen/“ → Vorname „Joseph“).
  - ALIA auf eine Person ohne Namen wird übergangen statt „Alias: @I3@“.

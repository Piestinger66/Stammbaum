# Plan 12: GEDCOM-Import (2026-11-14, fertig)

> **Für ausführende Agenten:** Schritt für Schritt umsetzen (TDD), nach jedem Schritt Kontrollpunkt
> mit dem Nutzer. **Commits und Pushes nur nach Freigabe** (CLAUDE.md). Browser-Prüfungen nur auf
> einer **Datenkopie** (launch-Eintrag `backend-test`), nie auf den echten Daten. **Downloads**
> (öffentliche Prüfdateien) nur nach ausdrücklicher Zustimmung, je Datei mit Quelle und Größe.

**Ziel:** Eine GEDCOM-Datei (5.5 / 5.5.1) aus einem anderen Ahnenprogramm als **neuen
Stammbaum** übernehmen. Nichts geht still verloren: Was nicht ins Datenmodell passt, landet lesbar
in den Anmerkungen; ein **Importbericht** zeigt, was wie übernommen wurde und was nicht ging.

**Architektur:** Drei Schichten im Backend, jede für sich testbar:
1. `services/gedcom_read.py` – Datei → Zeilen → Baum aus Datensätzen (Ebenen, Querverweise,
   CONC/CONT, Zeichensätze). Weiß nichts von Personen.
2. `services/gedcom_import.py` – Datensätze → Personen/Familien unseres Modells + Bericht.
3. `TreeManager.create_from_gedcom` + `POST /api/trees/from-gedcom` – wie „Aus Sicherung
   anlegen“: in einem Arbeitsordner bauen, erst bei Erfolg als neuen Baum übernehmen.

Datumsangaben liest `services/gedcom_dates.py` (bisher nur Schreiben) – Lesen und Schreiben an
einer Stelle, damit die Rundreise stimmt.

**Technik:** FastAPI, SQLAlchemy, pytest; Svelte 5, vitest. Keine neue Bibliothek: Die gängigen
Python-GEDCOM-Pakete sind unvollständig oder veraltet; Lesen ist überschaubar, ANSEL braucht eine
eigene kleine Tabelle.

---

## Entscheidungen des Nutzers (2026-11-14)

- **Ziel: immer ein neuer Stammbaum.** Zusammenführen mit einem bestehenden Baum (Dubletten) ist
  ein eigenes, späteres Thema.
- **Unbekanntes in die Anmerkungen + Importbericht.** Z. B. „Taufe: 12.03.1890 in Augsburg“,
  „Quelle: Kirchenbuch …“. Der Bericht listet zusätzlich, was gar nicht übernommen werden konnte.
- **Fotos erst mal nicht.** Nur im Bericht nennen (Person + Dateiname). „GEDCOM + Fotos als ZIP“
  kann später kommen.
- **Export ergänzen**, damit die eigene Rundreise (Export → Import) verlustfrei ist.
- **Testdaten:** eigene Rundreise (Testfamilie) **und** öffentliche Prüfdateien.
- **Installer** kommt ans Ende der ROADMAP; wie er getestet wird, klären wir dann.

## Abbildung GEDCOM → Datenmodell (verbindlich)

| GEDCOM | Stammbaum | Bemerkung |
|---|---|---|
| `INDI` | Person | |
| `NAME Vorname /Nachname/`, `GIVN`, `SPFX`+`SURN` | `given_names`, `surname` | es gewinnt, was mehr Wörter hat; Gleichstand → GIVN/SURN (geändert in Schritt 7) |
| 2. `NAME` mit `TYPE birth`/`maiden`, oder `_MARNM` bei Frauen | `birth_name` | Ehename vs. Geburtsname: Geburtsname = Name aus `TYPE birth/maiden`, sonst erster NAME |
| `NPFX` | `title` | |
| `SEX M/F/U` (`X` bei 7.0) | `sex` | dazu eigenes `_SB_SEX X` (Rundreise) |
| `BIRT` DATE/PLAC | `birth_date`, `birth_place` | |
| `DEAT` DATE/PLAC, auch `DEAT Y` | `death_date`, `death_place`, `deceased` | jedes DEAT oder BURI ⇒ `deceased` |
| `OCCU` (mehrere) | `occupation` | mit „, “ verbunden |
| `NOTE` (direkt oder `@N1@`), CONC/CONT | `notes` | |
| `CHR`/`BAPM`, `BURI`, `RESI`, `EDUC`, `RELI`, `EVEN`, … | `notes` | eine Zeile je Ereignis: „Taufe: 12.03.1890 in Augsburg“ |
| `SOUR` (Zitat/Datensatz) | `notes` | „Quelle: Titel, Seite“ |
| `OBJE` | – | nur im Bericht |
| `FAM` `HUSB`/`WIFE` | Partner 1/2 | |
| `MARR` (auch `MARR Y`) | `kind = marriage`, Datum/Ort | |
| `_SB_KIND partnership` | `kind = partnership` | eigenes Kennzeichen (Rundreise) |
| keins von beiden | `kind = unknown` | |
| `DIV` DATE | `end_date` | DIV ohne Datum → Anmerkung „geschieden (Datum unbekannt)“ |
| `CHIL` (Reihenfolge) | Kinder in dieser Reihenfolge | |
| `FAMC` + `PEDI adopted/foster` bzw. `ADOP` | `relation` | |

**Daten:** exakt (T/M/J, M/J, J), `ABT`/`CAL`/`EST` → um, `BEF` → vor, `AFT` → nach,
`BET … AND …` und `FROM … TO …` → zwischen. Alles andere (Datumsphrase in Klammern, `INT`,
andere Kalender `@#DJULIAN@`, Unlesbares) → kein Datum, Originaltext in die Anmerkungen + Bericht.

**Zeichensätze:** BOM bzw. `HEAD.CHAR`: UTF-8, UNICODE (UTF-16), ANSI/WINDOWS-1252, ASCII, ANSEL.
Fehlt die Angabe: UTF-8 versuchen, sonst Windows-1252. ANSEL über eigene Tabelle (diakritische
Zeichen stehen dort *vor* dem Grundbuchstaben).

**Robustheit:** Leerzeilen, führende Leerzeichen, alle Zeilenenden, Zeilen > 255 Zeichen, Tags in
Kleinbuchstaben, fehlende Querverweise (Bericht statt Absturz), doppelte Kinder, Familie ohne
Partner. Obergrenze Dateigröße wie bei Sicherungen.

## Export-Ergänzungen (Rundreise)

- `verstorben` ohne Datum/Ort → `1 DEAT Y` (Standard).
- Partnerschaft → `1 _SB_KIND partnership` an der Familie (andere Programme übergehen
  Unterstrich-Tags still).
- Divers → `1 SEX U` + `2 _SB_SEX X`.
- Zeilen > 255 Zeichen per `CONC` umbrechen (bekannte Grenze aus dem Export-Kommentar).

## Testdaten

1. **Eigene Fixtures** in `backend/tests/gedcom/` – kleine, selbst geschriebene Dateien, je ein
   Thema (Namen, Daten, Ereignisse, Kodierungen inkl. ANSEL und UTF-16, Fehlerfälle), im Stil
   verschiedener Programme. Keine echten Personendaten. Ins Repo.
2. **Rundreise:** Testfamilie → Export → Import → Vergleich aller Felder und Verknüpfungen
   (Fotos ausgenommen). Automatisch.
3. **Öffentliche Prüfdateien** – nur nach Zustimmung herunterladen, **lokal** in
   `testdata/gedcom/` (gitignored, Lizenzen teils unklar). Ein eigener Test läuft nur, wenn die
   Dateien da sind (sonst übersprungen): kein Absturz, Anzahl Personen/Familien stimmt.
   Kandidaten:
   - **TGC55C.ged** („Torture Test“, H. Eichmann, GEDCOM 5.5, fast alle Tags, ANSEL-Variante).
   - **royal92.ged** (gemeinfrei, ~3010 Personen / 1422 Familien) – Tempo und Masse.
   - Weitere aus der Sammlung *findmypast/gedcom-samples* (keine Lizenzangabe → nur lokal).

## Schritte

| # | Inhalt | Kontrollpunkt |
|---|---|---|
| 1 | Export-Ergänzungen (DEAT Y, `_SB_KIND`, `_SB_SEX`, CONC) – **erledigt 2026-11-14** | Tests grün |
| 2 | `gedcom_read`: Zeilen, Ebenen, Querverweise, CONC/CONT, Zeichensätze inkl. ANSEL – **erledigt 2026-11-14** | Fixtures lesbar |
| 3 | Daten lesen in `gedcom_dates` (inkl. Rundreise aller Formen) – **erledigt 2026-11-14** | Tests grün |
| 4 | `gedcom_import`: Personen, Familien, Kinder, Anmerkungen, Bericht – **erledigt 2026-11-14** | Rundreise Testfamilie verlustfrei |
| 5 | `create_from_gedcom` + Endpunkt (neuer Baum, Arbeitsordner, Fehler ändern nichts) – **erledigt 2026-11-14** | API-Tests |
| 6 | Oberfläche: Baummenü „Aus GEDCOM-Datei anlegen …“, Name aus Dateiname, Bericht anzeigen, danach öffnen + automatisch anordnen; im Fenster nativer Dialog – **erledigt 2026-11-14** | Browser auf Datenkopie |
| 7 | Öffentliche Prüfdateien (nach Zustimmung laden) + Praxistest – **erledigt 2026-11-14** | Bericht durchsehen |
| 8 | Doku: Anleitung „GEDCOM importieren“, design.md, ROADMAP, getestete Dateien – **erledigt 2026-11-14** | Nutzer liest gegen |

## Abweichungen

- **Schritt 2/4:** Testfälle stehen direkt in den Tests (kleine GEDCOM-Schnipsel je Thema) statt als
  Dateien in `backend/tests/gedcom/` – kürzer und beim Lesen des Tests sofort sichtbar.
- **Schritt 4 – Export-Lücke gefunden:** Beginn/Ende von Familien *ohne* Ehe (Partnerschaft, Art
  unbekannt) gingen beim Export verloren. Jetzt `1 EVEN` + `2 TYPE Partnerschaft`
  (bzw. `Verbindung`) / `Trennung` mit DATE/PLAC – andere Programme zeigen das als Ereignis – und
  eigenem `2 _SB_FIELD start|end`, über das der Import es wieder in die Felder schreibt.
- **Schritt 4 – Familienangaben:** Familien haben keine Anmerkungen. Verlobung, Familien-Notizen,
  Scheidung ohne Datum usw. landen bei **beiden Partnern**: „Verlobung (mit Maria Huber): 1913“,
  „Scheidung (mit …): Datum unbekannt“. Familie ganz ohne Partner → Bericht.
- **Schritt 4 – „verstorben“:** Jedes DEAT/BURI/CREM setzt das Häkchen, auch wenn ein Sterbedatum
  da ist (gleiche Bedeutung wie `living.py`). Die Rundreise vergleicht daher „tot ja/nein“.
- **Schritt 4 – Bericht** (`ImportReport`): Personen/Familien, Zeichensatz, Herkunftsprogramm,
  Zeilen in Anmerkungen je Art, unlesbare Daten, nicht Übernommenes (Fotos), Fehler der Datei
  (Verweise ins Leere, doppelte Personen, leere Familien, Zyklen – die Kind-Verknüpfung, die einen
  Zyklus schließen würde, wird weggelassen). Technisches (CHAN, RIN, _UID …) wird still übergangen,
  eigene Tags anderer Programme mit Wert („_GODP: Pate Hans“) kommen in die Anmerkungen.
- **Schritt 5:** `POST /api/trees/from-gedcom?name=…` (roher Body wie „Aus Sicherung“, Grenze
  1 GB) antwortet `{tree, report}`. Fehlercodes: `invalid_gedcom` (kein „0 HEAD“),
  `gedcom_empty` (keine Personen – kein leerer Baum), `gedcom_import_failed`; `name_taken` usw.
  vor dem Hochladen. Gebaut wird in `gedcom-<hex>/` im neuen Baumordner, bei Fehlern wird der
  ganze Baumordner entfernt.
- **Schritt 6:** Der Bericht erscheint im Panel, **bevor** der Baum geöffnet wird (Öffnen lädt die
  Seite neu – der Bericht wäre sonst weg); geöffnet wird per Knopf „Stammbaum öffnen“, angeordnet
  automatisch (Ansicht ohne Positionen → ELK). Im Programmfenster startet der Öffnen-Dialog
  (`POST /api/files/pick-gedcom`) im **Download-Ordner** (sonst Benutzerordner), weil die Datei
  aus einem anderen Programm kommt; der Dialog bekommt dafür jetzt die Dateitypen mitgegeben.
- **Schritt 7 – Prüfdateien:** geladen nach Zustimmung aus github.com/findmypast/gedcom-samples
  (keine Lizenzangabe → nur lokal, `/testdata/` in .gitignore): Torture Test TGC55C/TGC55CLF und TGC551/TGC551LF (nur ein Name je Person;
  alle ANSEL, CR bzw. CR+LF) und Queen.ged (MyHeritage, 4683 Personen,
  2863 Familien, ca. 1 s). royal92.ged war nicht auffindbar. `tests/test_gedcom_samples.py`
  läuft nur, wenn die Dateien da sind: alle Personen und nicht leeren Familien kommen an.
- **Schritt 7 – gefunden und behoben** (Auswahl des Nutzers: alle):
  - Zeichensatz wurde bei reinen CR-Zeilenenden nicht erkannt (ANSEL als Windows-1252 gelesen).
  - Zeilen ohne GEDCOM-Aufbau (MyHeritage bricht HTML-Notizen ohne CONT um) werden an den Wert
    davor angehängt statt verworfen; eine Sammelmeldung im Bericht.
  - HTML-Notizen werden zu lesbarem Text (nur wenn echte Tags darin stehen).
  - Namen: Text und GIVN/SURN widersprachen sich („Joseph Tag /Torture/“ mit GIVN „Joseph“) –
    jetzt gewinnt die Angabe mit mehr Wörtern; SPFX gehört zum Nachnamen.
  - Bisher still weggefallen, jetzt in den Anmerkungen: Notizen/Quellen am NAME, Notizen an
    FAMC/FAMS, ALIA („Alias: …“), ASSO („Bezugsperson: Name (Taufpate)“).
  - Deutsche Bezeichnungen für RESN (Sperrvermerk) und HLT-Verordnungen (BAPL, CONL, ENDL,
    SLGC, SLGS); Daten „abt.“/„bef.“/„aft.“ mit Punkt und „23 AD“ werden gelesen.
  - Bericht nennt verknüpfte Dateien „Datei“ statt „Foto“ (auch Web-Links, Ton, PDF).
- **Schritt 7 – bewusst so gelassen:** Daten vor Christus und anderer Kalender, „1076 or 1088“
  u. ä. bleiben als Originaltext in den Anmerkungen. Queen.ged hat ~620 echte Verweise ins Leere
  (Teilexport) – sie stehen einzeln im Bericht.
- **Schritt 8:** Auf Wunsch des Nutzers steht in der Doku, womit getestet wurde – design.md
  Abschnitt 8 (Tabelle mit Dateien, Größe, Zweck, Ergebnis), Anleitung „GEDCOM importieren“
  (Kurzfassung) und README (wie man die Prüfdateien lokal ablegt).

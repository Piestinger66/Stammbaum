# Plan 16: GEDCOM-7.0-Export und Export mit Fotos (ZIP/GEDZIP)

Stand: 2026-11-18 · Tranchen A (Exporter 7.0) und B (Archive + API) fertig; C–D offen.
API schon nutzbar (`version`, `photos`); die Oberfläche bietet die Schalter erst ab Tranche C.
Umsetzungsdetail B: GEDCOM-Antwort beim Speichern als eigene Klasse `GedcomSaveResult`
(`photos` erscheint nicht bei Sicherung/Bild).

## Ziel

Den Baum samt Fotos an Verwandte weitergeben können – in einem Format, das ihr Programm liest –
und den aktuellen Standard GEDCOM 7.0 anbieten (Nutzerwahl: „An Verwandte weitergeben“ +
„Moderner Standard“). Heute kann Stammbaum 5.5.1, 7.0 und GEDZIP lesen (Plan 12–14), aber nur
5.5.1 ohne Fotos schreiben; die Foto-Verweise darin (`photos/…`) zeigen ins Leere.

## Entscheidungen

1. **Zwei Schalter** im GEDCOM-Export (Nutzerwahl), „Lebende anonymisieren“ bleibt:

   | Format | Fotos mitgeben | Ergebnis |
   |---|---|---|
   | 5.5.1 (Standard) | aus | `stammbaum.ged` (wie heute) |
   | 5.5.1 | an | `stammbaum.zip` = `stammbaum.ged` + `photos/` |
   | 7.0 | aus | `stammbaum.ged` (7.0) |
   | 7.0 | an | `stammbaum.gdz` (GEDZIP) = `gedcom.ged` + `photos/` |

   Hinweis unter den Schaltern: „5.5.1 lesen fast alle Programme. 7.0 ist der neue Standard,
   aber noch nicht überall unterstützt.“
2. **Fotos aus → keine Foto-Verweise** in der Datei (statt ins Leere zeigender Pfade).
3. **Datenschutz** (Nutzerwahl): Anonymisierte Lebende bekommen kein Foto – weder Verweis noch
   Bild im Archiv.
4. **Fehlende Fotodatei** → nur dieses Foto weglassen, Export läuft. Meldung danach nennt die
   Zahl: „Exportiert – 12 Fotos“.
5. **Ein Exporter mit Versions-Angabe** (Nutzerwahl, statt zweitem Exporter oder „intern immer
   7.0“). Nur die Unterschiede verzweigen; Datenschutz-Filter, Familien, Daten sind gemeinsam.
6. **7.0-Unterschiede:**
   - Kopf: `1 GEDC / 2 VERS 7.0`, kein `CHAR`/`FORM`, kein `SUBM` nötig.
   - Divers als offizielles `SEX X` (kein `_SB_SEX`).
   - Fotos als eigene Medien-Datensätze `0 @O1@ OBJE / 1 FILE photos/… / 2 FORM image/jpeg`;
     an der Person `1 OBJE @O1@` mit offiziellem `2 CROP` (TOP/LEFT/HEIGHT/WIDTH) statt `_SB_CROP`.
   - Kein Umbruch per `CONC` (7.0 hat keine Längengrenze); Zeilenumbrüche in Notizen per `CONT`.
   - `@` nur am Wertanfang verdoppeln (7.0-Regel).
   - Aufzählungswerte groß: `PEDI ADOPTED|FOSTER`, `NAME … / 2 TYPE BIRTH`.
   - Partnerschaft ohne Ehe bleibt `EVEN` + `TYPE` + `_SB_KIND`/`_SB_FIELD` (kennt auch 7.0
     nicht eigens); `DEAT Y` bleibt. Kein `SCHMA` für die Eigen-Kennzeichen (in 7.0 erlaubt;
     bei Bedarf später).

## Aufbau

- **`services/gedcom_export.py`:** `export_gedcom(..., version="5.5.1"|"7.0", photos=None)`.
  `photos` = Namen der Fotodateien, die wirklich vorhanden sind; `None` = keine Verweise.
  Rückgabe: Text + Liste der tatsächlich verwendeten Fotos. Unterschiede in kleinen
  Funktionen (Kopf, Geschlecht, Foto-Verweis, Umbruch/Escaping, Aufzählungswerte).
- **Neu `services/gedcom_package.py`:** baut aus Text + Fotoliste `.zip` oder `.gdz` als
  temporäre Datei auf der Platte (nicht im RAM). Fotos `ZIP_STORED`, GEDCOM `ZIP_DEFLATED`.
- **API (`api/files.py`):** `GET /api/export/gedcom` zusätzlich `version` und `photos`; ohne
  Angaben wie heute. Fotoanzahl im Antwort-Header (z. B. `X-Stammbaum-Fotos`). Archive als
  `FileResponse` mit Löschen danach (BackgroundTask). `POST /api/files/save` bekommt dieselben
  Angaben, schreibt auch Archive und meldet die Fotoanzahl in `SaveResult`.
- **Frontend:** `GedcomPanel.svelte` zwei Schalter + Hinweis; `lib/api/files.ts` Abfrage,
  Dateinamen-Vorschlag (`.ged`/`.zip`/`.gdz`), Header lesen; Texte in `labels.de`.

## Sicherheit (Checkliste `~/.claude/memory/domain/sicheres-programmieren.md`)

- Fotonamen stammen aus der Datenbank – die kann aus einer fremden Sicherung kommen. Nur
  `is_valid_photo_name`, aufgelöster Pfad muss im Fotoordner liegen; Namen im Archiv vergeben
  wir selbst (`photos/<name>`, bzw. `gedcom.ged`/`stammbaum.ged`). Kein Pfad außerhalb des
  Fotoordners kann ins Archiv gelangen.
- Temporäre Archive nach dem Ausliefern löschen; Dateiname in `Content-Disposition` fest.
- Kein neuer Eingabeweg: kein Parser auf Fremddaten, kein ReDoS-/Laufzeit-Risiko hinzu.
- Anonymisierung gilt auch für Fotos (Entscheidung 3) – eigener Test.

## Tests

- **Rundreise** (wichtigster Test): alle vier Varianten exportieren und mit dem eigenen Import
  (`open_import_source`) wieder einlesen → Personen, Familien, divers, Partnerschaften, Fotos und
  Bildausschnitte gleich.
- **7.0-Einzelheiten:** `SEX X`, OBJE-Datensätze mit `CROP`, kein `CONC`, Großschreibung,
  `@`-Regel, Kopf.
- **Archive:** `.gdz` hat `gedcom.ged` im Wurzelverzeichnis, `.zip` `stammbaum.ged`; genau die
  verwendeten Fotos; fehlende Datei übersprungen; ungültiger Fotoname nie im Archiv.
- **Datenschutz:** anonymisierter Lebender ohne Foto-Verweis und ohne Bild im Archiv.
- **5.5.1 unverändert** bis auf Entscheidung 2 (bestehende Tests anpassen, nicht aufweichen).
- **vitest:** Abfrage, Dateiname, Meldung „n Fotos“.
- Browser-Prüfung über `sitzung.url`; echter Fenster-Test durch den Nutzer (Speichern-Dialog).

## Tranchen (je abschließen und committen)

- **A – Exporter 7.0 (Text):** Versions-Angabe, 7.0-Unterschiede, `photos`-Parameter, Tests.
- **B – Archive + API:** `gedcom_package.py`, Endpunkte, Rundreise-Tests mit Fotos,
  Sicherheitstests.
- **C – Oberfläche:** Schalter, Hinweis, Meldung; vitest; Browser-Prüfung; Fenster-Test Nutzer.
- **D – Doku:** `docs/anleitung.md`, `docs/design.md`, README, ROADMAP abhaken.

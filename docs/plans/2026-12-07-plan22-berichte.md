# Plan 22: Berichte als PDF (Personenblatt, Ahnenliste, Nachkommenliste)

Stand: 2026-12-07 · Entwurf mit Nutzer abgestimmt (Abschnitte 1–4) · Tranche A umgesetzt
(fpdf2 2.9.0 + fonttools, pypdf 7.3.0 dev; Noto Sans unhinted Regular/Bold/Italic + OFL.txt mit
Zustimmung geladen, `config.FONT_DIR`, `*.ttf binary` in .gitattributes; `text.py`; 901 pytest).
Tranche B umgesetzt (`index.py`, `content.py` mit `person_sheet`, 19 Tests, 920 pytest). Dabei
festgelegt: `Entry.name_refs` trägt die Belege „allgemein“, „Name“ und die zu Angaben ohne eigene
Zeile; Angehörige im Personenblatt nur mit Lebenszeile, ohne Belege/Foto/Anmerkungen; Tod ohne
Datum → „† verstorben“; Verbindung ohne Datum → „verheiratet“/„Partnerschaft“, Art „unbekannt“ →
„Verbindung …“ (wie GEDCOM-Export); Ende → „geschieden“/„getrennt …“; Eltern über Adoption/Pflege
mit Zeile „Adoptiveltern“/„Pflegeeltern“. Datenklassen in `content.py`, `index.py` importiert sie
(kein Kreisimport: `content.py` kennt `TreeIndex` nur für Typen).
Tranche C umgesetzt (`ancestors`, `descendants`, `tests/test_report_lists.py` mit 19 Tests inkl.
Last 2.000 Personen ≈ 0,7 s und Kreis per SQL; 939 pytest). Dabei festgelegt: Ahnenliste nimmt
die leibliche Elternfamilie, sonst die erste; Vater/Mutter über das Geschlecht, sonst Partner 1/2;
die Ehe der Eltern steht beim Vater (ohne Vater bei der Mutter), nur mit Datum/Ort/Ende.
Nachkommenliste als **ein Abschnitt ohne Überschrift** in Tiefenreihenfolge mit Einrückung (keine
Generationsblöcke – sie würden die d'Aboville-Folge zerreißen; `descendant_generation` bleibt
vorerst ungenutzt); Partnerzeile „⚭ 1905 in Wien mit Frau (* 1885, † 1910), geschieden 1930“,
Belege der Familie an dieser Zeile; Kind in zwei Familien desselben Elternteils zählt einmal;
Adoptiv-/Pflegekinder mit „(adoptiert)“/„(Pflegekind)“.
Tranche D umgesetzt (`pdf.py`, `api/reports.py`, `test_report_pdf.py` 14 + `test_api_reports.py`
18 Tests; 971 pytest). Dabei festgelegt: `Entry.crop` (Bildausschnitt; ohne eigenen Ausschnitt
der Standardausschnitt – Fotos immer quadratisch, Personenblatt 45 mm/600 px, Listen 18 mm/200 px);
unlesbares Foto entfällt still; Ringe bündig am Textanfang, „⚭“ mitten im Text (z. B. in
Anmerkungen) wird „oo“; Kopfzeile erst ab Seite 2 (Seite 1 hat den großen Titel); Quellen am Ende
unter „Quellen“; Download-Dateiname als ASCII-Fassung plus `filename*=utf-8''…`; Endpunkte als
Sync-Funktionen (FastAPI nimmt dafür selbst den Threadpool); `GET /api/reports/{kind}` nimmt die
Optionen als Query-Modell mit `extra="forbid"`; Speichern baut das PDF vor dem Dialog (Fehler wie
„Person fehlt“ öffnen keinen Dialog). Muster-PDFs angesehen: Layout, Ringe, Foto, Fußnoten passen.
Tranche E umgesetzt (`lib/reports.ts`, `lib/api/reports.ts` je mit Tests, `ReportPanel.svelte`,
Seitenleiste „Berichte …“, Knopf „Bericht …“ im Personenformular; 306 vitest, check/build grün).
Dabei festgelegt: Personensuche über die vorhandene `SearchBox`; im Browser meldet das Panel
„Bericht „…“ erstellt (n Seiten).“, im Fenster „Gespeichert: „…“ (n Seiten).“; `nativeSaveDialog`
aus `lib/api/files.ts` exportiert. Browser-Prüfung im Baum „Testfamilie“ (neuer Testordner im
Scratchpad, Testfamilie frisch geladen): alle drei Berichte mit/ohne Häkchen, Generationen 2/0,
unbekannte Person, Hinweis „gilt als lebend“, Fehltext bei „100“, Weg über das Personenformular.
Dabei gefunden und behoben: anonymisierte Person ohne bekannten Partner bekam eine Partnerzeile
mit nur „Verbindung“ (Test ergänzt, 972 pytest).
Tranche F1 umgesetzt: Anleitung Abschnitt „Berichte als PDF“ (Bedienung, Nummern, Zeichen,
Datenschutz) plus Zeile in der Seitenleisten-Tabelle; design.md „Berichte als PDF“; README
Funktionsliste und Lizenzen (fpdf2 LGPL-3.0, Noto Sans OFL); ROADMAP [x]. F2 Fenster-Test vom Nutzer bestätigt (2026-12-07: „Fenster läuft, Speichern klappt“).
F3 Security-Scan (2026-12-07, manuell in 4 Tranchen nach Checkliste): API ohne Befund; pdf.py –
Pixelgrenze (MAX_PIXELS) vor dem Dekodieren von Fotos ergänzt (Fotos aus wiederhergestellten
Sicherungen sind ungeprüft); index/content – Anonymisierung dicht, „alle Generationen“ jetzt
höchstens 99 (`MAX_GENERATIONS`), sonst Absturz bei Kekule-Zahlen über 4.300 Stellen bzw.
quadratisch wachsende d'Aboville-Nummern bei langen Importketten; Frontend ohne Befund (kein
`{@html}`, Berichtsart aus fester Liste, npm audit 0). Je ein Test pro Befund, 974 pytest.
F4: gepusht (0f6b10b), CI grün (Frontend und Backend). **Plan 22 FERTIG.**
**Ehezeichen (Nutzerwahl 2026-12-07): Ringe zeichnen.** Noto Sans hat kein „⚭“ (U+26AD) und
kein „∞“. Der Inhalt behält „⚭“ (`text.MARRIAGE`) als Kennzeichen am Zeilenanfang; `pdf.py`
(Tranche D) setzt an seiner Stelle zwei verschlungene Kreise in Schrifthöhe und den Rest der
Zeile dahinter. Test in D1: das Zeichen erscheint nie als Text im PDF, die Seite enthält die
Zeichnung.

**Ziel:** Drei druckfertige PDF-Berichte – Personenblatt, Ahnenliste, Nachkommenliste – mit
Fotos, Quellenangaben und Anmerkungen; auf Wunsch mit anonymisierten Lebenden.

**Architektur:** Das Backend baut die Berichte (Weg 1, Nutzerwahl 2026-12-07): `content.py`
erzeugt aus der Datenbank reine Datenobjekte (schon anonymisiert, nummeriert, mit Fußnoten),
`text.py` formuliert Daten und Lebenszeilen auf Deutsch, `pdf.py` setzt das Ergebnis mit `fpdf2`.
Ausgeliefert wird wie beim GEDCOM-Export: im Browser als Download, im Programmfenster über den
nativen Speichern-Dialog.

**Technik:** FastAPI + SQLAlchemy, neu `fpdf2` (reines Python) und Schrift Noto Sans (OFL);
für Tests `pypdf` (nur dev). Frontend Svelte 5 + TypeScript. Tests:
`backend/.venv/Scripts/python.exe -m pytest`, in `frontend`: `npx vitest run`, `npm run check`.
Commits nur auf Anfrage des Nutzers; je Tranche anbieten.

---

## Entscheidungen (Nutzerwahl 2026-12-07)

1. **Berichte:** Personenblatt, Ahnenliste, Nachkommenliste. Kein Familienblatt in Version 1.
2. **Datenschutz:** Häkchen „Lebende anonymisieren“, Standard **aus**. Regel wie beim
   GEDCOM-Export (`domain/living.py`). Anonymisierte Person: Name „Lebende Person“, keine Daten,
   kein Foto, keine Anmerkungen, keine Belege; Verwandtschaft bleibt sichtbar. Familien mit einem
   lebenden Partner: Art der Verbindung bleibt, Datum/Ort entfallen. Ist die Hauptperson lebend,
   wird auch sie anonymisiert; das Panel weist darauf hin.
3. **Inhalte:** Fotos, Quellenangaben, Anmerkungen – je ein Häkchen, Standard an.
   Rechercheaufgaben kommen nicht in Berichte.
4. **Generationen:** Feld 1–99 bei den Listen, Standard „alle“. Ahnenschwund/Doppelte: nur der
   erste Auftritt ausführlich, danach „siehe Nr. …“.
5. **Nummern:** Ahnenliste nach Kekule (1 Proband, 2 Vater, 3 Mutter, 2n/2n+1),
   Nachkommenliste nach d'Aboville (1, 1.1, 1.2, 1.1.1 …; Kinder je Person über alle ihre
   Familien fortlaufend gezählt, Reihenfolge wie im Baum).
6. **Layout:** A4 hochkant; Kopfzeile Berichtstitel; Fußzeile „Ahnengrün · Baumname ·
   erstellt am TT.MM.JJJJ · Seite x von y“; Quellen als hochgestellte Nummern mit
   Anmerkungsliste am Ende; leere Felder entfallen; Eintragskopf nie allein am Seitenende.
7. **Bedienung:** Seitenleiste → Export → „Berichte“ und Knopf „Bericht …“ im Personenformular
   (Person vorausgewählt). Panel: Bericht, Person (Suchfeld), Generationen, vier Häkchen,
   „PDF erstellen“ → Meldung „Gespeichert: … (n Seiten)“.

**Kleine Abweichung vom Entwurf (technisch, gleiches Verhalten):** Statt `POST /api/files/save`
um die Art `"report"` zu erweitern, bekommt der Bericht einen eigenen Speichern-Endpunkt
`POST /api/reports/{art}/save` – die Berichtsoptionen passen nicht in `SaveRequest`
(`extra="forbid"`), und so bleibt `files.py` unberührt. Zielpfad kommt weiterhin nur aus dem
Dialog.

Nicht in Version 1: Familienblatt, Querformat, eigene Schriften/Farben, Register (Namens-/
Ortsindex), Berichte über mehrere Personen auf einmal, Rechercheaufgaben im Bericht.

## Dateien

```
backend/stammbaum/services/reports/__init__.py   öffentliche Funktion build_report(...)
backend/stammbaum/services/reports/text.py       Datum, Ort, Lebenszeile, Generationsnamen
backend/stammbaum/services/reports/index.py      TreeIndex: Personen, Eltern, Familien, Belege
backend/stammbaum/services/reports/content.py    Report/Section/Entry/Line + drei Erzeuger
backend/stammbaum/services/reports/pdf.py        render_pdf(report, photo_dir) -> RenderedPdf
backend/stammbaum/assets/fonts/NotoSans-{Regular,Bold,Italic}.ttf + OFL.txt
backend/stammbaum/api/reports.py                 GET /api/reports/{kind}, POST …/save, summary
backend/tests/test_report_text.py, test_report_content.py, test_report_pdf.py,
backend/tests/test_api_reports.py
frontend/src/lib/reports.ts (+ .test.ts)          Standardwerte, Dateiname, Abfrageparameter
frontend/src/lib/api/reports.ts                   Download bzw. Speichern-Dialog
frontend/src/components/ReportPanel.svelte
geändert: api/__init__/main.py (Router), Sidebar.svelte, App.svelte, PersonForm.svelte,
          labels.de.ts, lib/icons.ts, pyproject.toml/uv.lock, docs (Tranche F)
```

## Datenobjekte (content.py)

```python
@dataclass(frozen=True)
class Line:
    text: str                       # fertig formuliert, z. B. "* 12. März 1890 in Novi Sad"
    refs: tuple[int, ...] = ()      # Fußnotennummern (1-basiert)

@dataclass
class Entry:
    person_id: int | None           # None nur bei reinen Hinweis-Einträgen
    number: str                     # "12", "1.2.1" oder "" (Personenblatt)
    name: str                       # "Karl Berger (geb. …)" bzw. "Lebende Person"
    lines: list[Line]
    photo: Path | None = None       # schon geprüft über photos.photo_file()
    see: str | None = None          # "siehe Nr. 12" bei Doppelten – dann keine lines/photo
    notes: str | None = None        # Anmerkungen im Volltext
    indent: int = 0                 # Nachkommenliste: Generationstiefe
    partners: list[Line] = field(default_factory=list)  # "⚭ 1912 in Wien mit …"

@dataclass
class Section:
    heading: str                    # "2. Generation – Eltern", "Eltern", "Partner und Kinder"
    entries: list[Entry]

@dataclass
class Report:
    title: str                      # "Ahnenliste von Karl Berger"
    summary: str                    # "5 Generationen, 23 Personen" (Personenblatt: "")
    tree_name: str
    sections: list[Section]
    footnotes: list[str]            # Index i → Fußnote i+1
    empty_hint: str | None = None   # "Keine Vorfahren eingetragen."
    filename: str = ""              # "Ahnenliste Karl Berger.pdf" (bereinigt)

@dataclass(frozen=True)
class ReportOptions:
    photos: bool = True
    sources: bool = True
    notes: bool = True
    anonymize_living: bool = False
    generations: int | None = None  # None = alle; sonst 1–99
```

Fußnoten: Text = „Titel, Autor, Archiv, Signatur, Fundstelle“ (leere Teile weg); gleiche
Kombination (Quelle, Fundstelle) bekommt dieselbe Nummer. Zuordnung: Beleg-`fact`
`birth`/`death`/`occupation`/`name` → zugehörige Zeile, `general` → Namenszeile;
Familienbelege `marriage`/`end` → Partnerzeile.

---

## Tranche A – Grundlage: Abhängigkeiten, Schrift, `text.py`

- [ ] **A1 Abhängigkeiten:** `uv add fpdf2` und `uv add --dev pypdf` (in `backend`). Prüfen:
      `uv.lock` aktualisiert, `uv sync --locked` grün. fpdf2 zieht Pillow (schon da),
      `defusedxml`, `fonttools` mit – in der Plan-Notiz festhalten.
- [ ] **A2 Schrift:** Noto Sans Regular/Bold/Italic (TTF) + `OFL.txt` nach
      `backend/stammbaum/assets/fonts/`. **Download nur nach Zustimmung des Nutzers** (Quelle:
      offizielles Repo `notofonts/latin-greek-cyrillic` bzw. Google Fonts; Dateiname, Quelle,
      Größe vorher nennen). Prüfen, dass `pyproject.toml` die Assets ins Paket nimmt (wie
      `stammbaum.ico`). Test: Dateien vorhanden, Lizenzdatei vorhanden.
- [ ] **A3 Test zuerst – `tests/test_report_text.py`:**
      ```python
      def test_dates():
          assert fuzzy(FuzzyDate(date1=PartialDate(year=1890, month=3, day=12))) == "12. März 1890"
          assert fuzzy(FuzzyDate(date1=PartialDate(year=1890, month=3))) == "März 1890"
          assert fuzzy(FuzzyDate(qualifier="about", date1=PartialDate(year=1890))) == "um 1890"
          assert fuzzy(FuzzyDate(qualifier="before", date1=PartialDate(year=1900))) == "vor 1900"
          assert fuzzy(FuzzyDate(qualifier="after", date1=PartialDate(year=1900))) == "nach 1900"
          assert fuzzy(FuzzyDate(qualifier="between", date1=PartialDate(year=1880),
                                 date2=PartialDate(year=1885))) == "zwischen 1880 und 1885"

      def test_event_and_life_line():
          assert event("*", d1890, place("Novi Sad")) == "* 12. März 1890 in Novi Sad"
          assert event("*", None, place("Novi Sad")) == "* in Novi Sad"
          assert event("*", None, None) is None
          assert life_line(birth=("12. März 1890", "Novi Sad"), death=("1960", "Wien")) \
              == "* 12. März 1890 in Novi Sad, † 1960 in Wien"
          assert place_text(name="Wien", parish="St. Stephan") == "Wien (Kirchengemeinde St. Stephan)"

      def test_names_and_generations():
          assert display_name(title="Dr.", given="Karl", surname="Berger", birth_name="Lindner") \
              == "Dr. Karl Berger (geb. Lindner)"
          assert display_name(title=None, given="", surname="", birth_name=None) == "(ohne Namen)"
          assert ancestor_generation(1) == "1. Generation – Proband"
          assert ancestor_generation(4) == "4. Generation – Urgroßeltern"
          assert ancestor_generation(6) == "6. Generation – Urururgroßeltern"
          assert ancestor_generation(7) == "7. Generation"
          assert descendant_generation(2) == "2. Generation – Kinder"
          assert descendant_generation(4) == "4. Generation – Urenkel"

      def test_safe_filename():
          assert safe_filename("Ahnenliste Dr. Karl Berger/..") == "Ahnenliste Dr Karl Berger.pdf"
          assert safe_filename("") == "Bericht.pdf"
      ```
      Ausführen → FAIL (Modul fehlt).
- [ ] **A4 Umsetzen `text.py`:** `MONTHS`-Tupel, `partial()`, `fuzzy()`, `place_text()`,
      `event(symbol, date, place)`, `life_line()`, `display_name()`, `ancestor_generation()`,
      `descendant_generation()` (Kinder, Enkel, Urenkel, Ururenkel; danach nur „n. Generation“),
      `safe_filename()` (gleiche Regel wie `files._safe_name`: nur `\w`, `-`, Leerzeichen;
      ≤ 80 Zeichen; Endung `.pdf`). Keine Regex mit verschachtelten Quantoren.
- [ ] **A5** Tests grün, `uv run ruff check` + `ruff format stammbaum tests` (nur neue Dateien
      prüfen). Commit anbieten: „Berichte: Grundlage (fpdf2, Schrift, Texte)“.

## Tranche B – `index.py` und Personenblatt-Inhalt

- [x] **B1 Test zuerst – `test_report_content.py` (Personenblatt):** Testdaten über die
      vorhandenen Fixtures (`session`, Services wie in `test_gedcom_export.py`). Fälle:
      - Person mit Geburt/Tod/Ort/Beruf → Abschnitt „Lebensdaten“ mit drei Zeilen; leeres
        Feld erzeugt keine Zeile.
      - Eltern, zwei Familien mit je Kindern (Adoptivkind mit „(adoptiert)“), Geschwister
        (Halbgeschwister einmal, ohne die Person selbst).
      - Belege: zwei Belege derselben Quelle + Fundstelle → eine Fußnote; Nummern an der
        richtigen Zeile; `sources=False` → keine Fußnoten, keine refs.
      - `notes=False` → `entry.notes is None`; `photos=False` → `photo is None`; fehlende
        Fotodatei → `photo is None`, kein Fehler.
      - Anonymisierung: lebendes Kind → „Lebende Person“, keine Zeilen; Ehe mit lebendem
        Partner → Zeile nur „⚭ mit Lebende Person“; Belege zu Lebenden fehlen ganz
        (auch als Fußnote). Ohne Häkchen: alles vollständig.
      - Hauptperson lebend + anonymisieren → Titel „Personenblatt: Lebende Person“.
      - Unbekannte Person → `LookupError` (API macht daraus 404).
- [x] **B2 Umsetzen `index.py`:** `TreeIndex.load(session, photo_dir, options, today)` lädt
      einmal `list_persons`, `list_families`, `all_citations` (mit Quellen) und baut Wörterbücher:
      `persons`, `parents_of[child] -> list[Family]`, `families_of[person] -> list[Family]`,
      `citations[(owner, id, fact)]`, `living: set[int]` (nur bei `anonymize_living`). Methoden:
      `name(pid)`, `facts(pid) -> list[Line]`, `photo(pid)`, `notes(pid)`, `partner_line(fam, pid)`,
      `cite(citations) -> tuple[int, ...]` (vergibt Fußnotennummern, entdoppelt).
- [x] **B3 Umsetzen `content.person_sheet(index, person_id) -> Report`.**
- [x] **B4** Tests grün, ruff. Commit anbieten.

## Tranche C – Ahnen- und Nachkommenliste

- [x] **C1 Test zuerst (Ahnenliste):**
      - Drei Generationen → Nummern 1, 2, 3, 4–7; fehlende Mutter → Nummer 3 fehlt, 6/7 auch;
        Überschriften „2. Generation – Eltern“ usw.; Zusammenfassung „3 Generationen, 6 Personen“.
      - Ahnenschwund (Cousins heiraten): zweite Fundstelle `see == "siehe Nr. 12"`, ohne Zeilen;
        Vorfahren hinter dem Verweis werden nicht erneut aufgeführt.
      - `generations=2` → nur 1–3.
      - Keine Eltern → `empty_hint == "Keine Vorfahren eingetragen."`, Proband trotzdem da.
- [x] **C2 Test zuerst (Nachkommenliste):**
      - Nummern 1, 1.1, 1.2, 1.1.1 über zwei Familien fortlaufend; `indent` = Tiefe;
        `partners` je Familie „⚭ 1912 in Wien mit Hans Lindner (* … † …)“, ohne Datum nur
        „⚭ mit …“; Art „Partnerschaft“ statt ⚭ bei `kind != married`.
      - Person doppelt erreichbar (Nachkommen heiraten untereinander) → zweiter Auftritt
        „siehe Nr. 1.1.2“.
      - `generations=1` → nur Proband; keine Kinder → „Keine Nachkommen eingetragen.“
- [x] **C3 Test Last/Kreis:** künstlicher Baum mit 2.000 Personen (10 Generationen
      Nachkommen, Ahnenkette) → beide Listen in < 2 s; Kreis in den Daten (direkt per SQL
      angelegt, wie ihn ein fehlerhafter Import liefern könnte) → endet, jede Person einmal
      ausführlich.
- [x] **C4 Umsetzen** `content.ancestors(index, pid)` (Breitensuche mit Kekule-Nummer, Menge
      `seen: dict[pid, number]`) und `content.descendants(index, pid)` (Tiefensuche iterativ
      mit Stapel, keine Rekursion, gleiche `seen`-Regel). Generationsgrenze beachten.
- [x] **C5** Tests grün, ruff. Commit anbieten.

## Tranche D – PDF und API

- [x] **D1 Test zuerst – `test_report_pdf.py`** (Text mit `pypdf.PdfReader(...).pages[i].extract_text()`):
      - Ergebnis beginnt mit `%PDF-`; `RenderedPdf.pages` stimmt mit `len(reader.pages)`.
      - Namen mit „č“, „ő“, „ß“ sind im Text lesbar; Fußzeile „Seite 1 von n“ und Baumname.
      - Notiz mit `**fett**` und `<b>` erscheint wörtlich (kein Markdown/HTML).
      - Mit Foto: Seite enthält ein Bild (`page.images` nicht leer); ohne Foto keines.
      - 300 Einträge → mehrere Seiten, kein Eintragskopf allein am Seitenende (Prüfung:
        letzte Zeile jeder Seite ist kein Eintragskopf ohne folgende Zeile – über
        Hilfsfunktion `_needs_break(height_left, head_height)` getestet).
- [x] **D2 Umsetzen `pdf.py`:** Klasse `_Doc(FPDF)` mit `header()`/`footer()`
      (`alias_nb_pages`), Schrift aus `assets/fonts` per `add_font`, nur `cell`/`multi_cell`
      (nie `write_html`, `markdown=False`). Foto: Pillow öffnet die von `photo_file()`
      gelieferte Datei, schneidet auf `crop_of(person)` zu, verkleinert (Personenblatt
      600 px, Listen 200 px), JPEG in `BytesIO` → `image()`. Hochgestellte Nummern über
      kleinere Schrift + `char_vpos="SUP"`. Rückgabe `RenderedPdf(data: bytes, pages: int)`.
- [x] **D3 Test zuerst – `test_api_reports.py`:**
      - `GET /api/reports/person?person_id=…` → 200, `application/pdf`, Header
        `X-Stammbaum-Seiten`, `Content-Disposition` mit `filename*=utf-8''…` bei Umlauten.
      - `kind` unbekannt → 422; `generations=0`/`100` → 422; Person fehlt → 404
        (`code: person_not_found`).
      - Ohne Sitzungsgeheimnis/Pflicht-Header abgelehnt (wie andere Endpunkte, `test_security.py`).
      - `POST /api/reports/ancestors/save` mit Fake-Dialog (wie `test_files_save.py`):
        schreibt Datei, Antwort `{saved, pages}`; Abbruch → `{saved: null, pages: 0}`;
        ohne Dialog → 404 `no_save_dialog`; zusätzliches Feld `path` → 422 (`extra="forbid"`).
      - `GET /api/reports/summary?person_id=` → `{living_main: bool}` für den Panel-Hinweis.
- [x] **D4 Umsetzen `api/reports.py`:** `ReportKind = Literal["person","ancestors","descendants"]`,
      Query-/Body-Modell `ReportRequest` (`extra="forbid"`, `generations: int | None =
      Field(None, ge=1, le=99)`, Häkchen mit Standard aus Entscheidung 2/3), Erzeugung im
      Threadpool (`run_in_threadpool`), Router in `main.py` eintragen.
- [x] **D5** Alle pytest grün (bisher 875 + neue), ruff. Commit anbieten.

## Tranche E – Oberfläche

- [x] **E1 Test zuerst – `lib/reports.test.ts`:** `defaultOptions()` (Fotos/Quellen/Anmerkungen
      an, anonymisieren aus, Generationen leer = alle), `reportQuery(options)` (lässt
      `generations` weg, wenn leer; Werte 1–99), `validGenerations('0'|'100'|'abc')` → Fehler-
      text, `reportMessage(saved, pages)` → „Gespeichert: X.pdf (12 Seiten)“, Abbruch → null.
- [x] **E2 Umsetzen** `lib/reports.ts`, `lib/api/reports.ts` (gleiches Muster wie
      `saveFile` in `lib/api/files.ts`: Capabilities → Dialog oder Download), Texte in
      `labels.de.ts`, Icon `report` in `lib/icons.ts`.
- [x] **E3 `ReportPanel.svelte`:** Felder wie Entscheidung 7; Personensuche mit der vorhandenen
      Suchlogik (`lib/search.ts`, wie im Verbinden-Panel); Generationen nur bei Listen;
      Hinweis bei lebender Hauptperson + Häkchen; Knopf während der Arbeit gesperrt.
- [x] **E4 Einbinden:** `Sidebar.svelte` Export-Gruppe → „Berichte“; `App.svelte` Auswahl
      `{ kind: 'report', personId? }`; `PersonForm.svelte` Knopf „Bericht …“ (bei ungespeicherten
      Änderungen vorhandene Abfrage `lib/unsaved.ts` nutzen).
- [x] **E5** `npx vitest run`, `npm run check`, `npm run build` grün. **Browser-Prüfung nur
      im Baum „Testfamilie“ im Testordner** (nie Echtdaten): alle drei Berichte mit/ohne
      Häkchen herunterladen, PDF-Seitenzahl und Inhalt stichprobenartig prüfen. Commit anbieten.

## Tranche F – Doku, Prüfung, Abschluss

- [x] **F1 Doku:** `docs/anleitung.md` Abschnitt „Berichte“ (Bedienung, Nummern erklärt,
      Datenschutz-Häkchen); `docs/design.md` Abschnitt „Berichte“ (Weg 1 mit Begründung,
      Nummernsysteme, Anonymisierung, Schrift/Lizenz); README Funktionsliste; ROADMAP Eintrag [x];
      Plan auf FERTIG.
- [x] **F2 Fenster-Test durch den Nutzer:** Speichern-Dialog im Programmfenster mit Testordner.
- [x] **F3 Security-Scan** der Änderung (`/claude-security` oder `/security-review`) – Start
      nach kurzer Bestätigung durch den Nutzer; Befunde beheben.
- [x] **F4** Commit + Push nur auf Anfrage; danach CI prüfen.

---

## Sicherheit (Checkliste `sicheres-programmieren.md`)

- **Lokale API:** neue Endpunkte unter `/api` → gleiches Sitzungsgeheimnis, Pflicht-Header,
  Origin-Prüfung wie alle anderen; Test in D3.
- **Pfade:** Zielpfad nur aus dem nativen Dialog, nie aus der Anfrage (`extra="forbid"`);
  Fotos nur über `photos.photo_file()` (prüft Dateinamen) – kein Pfad-Traversal über
  `photo_path` aus importierten Daten. Dateiname für den Dialog über `safe_filename()`.
- **Fremde Inhalte im PDF:** Namen/Notizen stammen evtl. aus GEDCOM-Importen → nur als
  Klartext setzen (`cell`/`multi_cell`, kein `write_html`, kein Markdown); Test in D1.
- **Last:** Doppelte/Kreise werden über `seen` abgefangen, Iteration statt Rekursion,
  Generationen auf 1–99 begrenzt; Lasttest in C3. Bilder vor dem Einbetten verkleinert.
- **Abhängigkeiten:** `fpdf2`, `pypdf` im Lockfile, Dependabot deckt `uv` ab. Schrift mit
  Lizenzdatei (OFL) im Repo; Download nur mit Zustimmung.
- **Datenschutz:** Anonymisierung in `content.py` vor dem Setzen – was anonymisiert ist,
  erreicht `pdf.py` gar nicht; Test, dass der Name eines Lebenden nicht im PDF-Text steht.
- **Security-Scan** vor dem Push als eigener Schritt (F3).

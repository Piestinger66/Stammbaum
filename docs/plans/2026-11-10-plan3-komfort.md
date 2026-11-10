# Plan 3: Komfort – Foto, Zweige ein-/ausblenden, Suche

> **Für ausführende Agenten:** Mit `executing-plans` umsetzen. Schritte sind Checkboxen (`- [ ]`).
> **Commits und Pushes nur nach Freigabe durch den Nutzer** (CLAUDE.md). Neue Pakete (Task 1)
> vorher ankündigen.

**Ziel:** Drei Komfortfunktionen aus Phase 2: ein Foto je Person (Upload, Anzeige auf der Karte und
im Formular), Zweige ein- und ausblenden (Vorfahren und Nachkommen je Person) und eine Namenssuche,
die zur gefundenen Person springt.

**Zuschnitt (Nutzer, 2026-11-10):** Plan 3 = Komfort. Farben, weitere Darstellungen und das
pywebview-Fenster folgen in Plan 4.

**Entscheidungen des Nutzers (2026-11-10):**

| Thema | Entscheidung |
|---|---|
| Ein-/Ausblenden | Je Karte ein Schalter für **Vorfahren** und einer für **Nachkommen**; eingeklappt zeigt „+n“, wie viele Personen verborgen sind |
| Merken | Zustand im Browser (`localStorage`); Phase 3 übernimmt das später in gespeicherte Ansichten |
| Suche | Vor-, Nach- und Geburtsname, unabhängig von Groß-/Kleinschreibung und Akzenten; Trefferliste → Karte zentrieren, auswählen, verdeckte Zweige automatisch aufklappen |
| Fotoablage | Dateien im Datenordner (Original + Vorschaubild), Sicherung wird ZIP (DB + Fotos) |
| Kartenfoto | Rundes Vorschaubild links, alle Karten breiter, Platzhalter mit Initialen bei fehlendem Foto |

**Tech-Stack-Änderung:** Backend bekommt **Pillow** (Bildprüfung, Verkleinern, Metadaten entfernen).
Bewusst **kein** `python-multipart`: Der Upload schickt die Bilddatei als rohen Request-Body
(`PUT` mit `Content-Type: image/…`) – das reicht für eine Datei und spart eine Abhängigkeit.

**Konventionen:** wie Plan 2 – Bezeichner englisch, Kommentare/UI deutsch, Texte in `labels.de.ts`,
Logik in `.ts` mit Vitest-Tests, Komponenten dünn und im Browser geprüft. Backend testgetrieben
(pytest). Befehle für das Backend in `backend/`, für das Frontend in `frontend/`.

---

## Dateistruktur (neu bzw. geändert)

```
backend/stammbaum/
├── config.py                 # + photo_dir
├── services/photos.py        # NEU: prüfen, speichern, Vorschaubild, löschen
├── services/backup.py        # ZIP statt .db
├── services/persons.py       # Löschen räumt Fotos mit ab
├── services/gedcom_export.py # + OBJE-Verweis auf das Foto
├── api/photos.py             # NEU: PUT/GET/DELETE /api/persons/{id}/photo
├── schemas.py                # PersonOut + photo_url
└── seed.py                   # --reset leert auch den Fotoordner
backend/tests/test_photos.py, test_backup.py (angepasst)
frontend/src/
├── lib/tree/collapse.ts      # NEU: Sichtbarkeit bei eingeklappten Zweigen (+ Test)
├── lib/collapseStore.ts      # NEU: Zustand + localStorage (+ Test)
├── lib/search.ts             # NEU: Normalisieren, Treffer, Rangfolge (+ Test)
├── lib/tree/panzoom.ts       # + centerOn (+ Test)
├── lib/tree/layout.ts        # CARD_W 180 → 250
├── lib/api/client.ts         # + uploadPhoto, deletePhoto
├── lib/types.ts, labels.de.ts
└── components/
    ├── SearchBox.svelte      # NEU
    ├── PersonCard.svelte     # Foto/Initialen, Klapp-Schalter
    ├── PersonForm.svelte     # Fotobereich
    ├── TreeView.svelte       # centerOnPerson, Klapp-Ereignisse
    ├── Toolbar.svelte, App.svelte
```

---

## Chunk 1: Foto (Backend)

### Task 1: Pillow hinzufügen

- [x] Nutzer ankündigen: `uv add pillow` (Herkunft: PyPI, Projekt python-pillow, BSD-artige Lizenz)
- [x] `uv add pillow`, `uv run pytest` grün

### Task 2: Fotodienst `services/photos.py`

**Ablage:** `data/photos/<person_id>-<token>.<ext>` (Original) und `…-<token>.thumb.jpg`
(Vorschau). `photo_path` speichert nur den Dateinamen des Originals (relativ zu `photo_dir`).
Der zufällige `token` (8 Hex-Zeichen) ändert sich bei jedem Upload → kein veraltetes Bild aus
dem Browser-Cache.

**Regeln (Sicherheit zuerst):**
- Erlaubt: JPEG, PNG, WebP – erkannt **am Inhalt** (Pillow), nicht an Dateiname/Content-Type
- Höchstens 20 MB und 50 Megapixel (Schutz vor „Dekompressionsbomben“: `Image.MAX_IMAGE_PIXELS`
  setzen, `DecompressionBombWarning` als Fehler behandeln)
- Ausrichtung aus EXIF übernehmen (`ImageOps.exif_transpose`), dann **ohne Metadaten** speichern
  (entfernt u. a. GPS-Koordinaten). Hinweis: Dafür wird das Bild neu kodiert – JPEG mit
  Qualität 95 (sichtbar verlustfrei), PNG verlustfrei. Volle Auflösung bleibt erhalten.
- Vorschaubild: quadratisch zugeschnitten (`ImageOps.fit`), 160 × 160 px, JPEG
- Dateipfade nur aus DB-Wert + `photo_dir` bilden und prüfen, dass sie in `photo_dir` liegen

- [x] Tests zuerst (`tests/test_photos.py`, Testbilder mit Pillow im Speicher erzeugen):
  - gültiges JPEG/PNG/WebP wird gespeichert, Vorschau ist 160 × 160
  - Textdatei, GIF, kaputtes JPEG → `DomainError("invalid_image")`
  - zu groß (Bytes) → `DomainError("image_too_large")`; zu viele Pixel → ebenso
  - EXIF mit GPS-Tag ist nach dem Speichern entfernt; Hochformat-EXIF wird gedreht
  - neues Foto ersetzt das alte, alte Dateien sind gelöscht
  - `delete_photo` entfernt Dateien und setzt `photo_path = None`
  - manipulierter `photo_path` (`../stammbaum.db`) wird nicht ausgeliefert/gelöscht
- [x] Umsetzen: `save_photo(session, person, data: bytes, photo_dir)`, `delete_photo(...)`,
  `photo_file(person, photo_dir, size: Literal["full", "thumb"]) -> Path`
- [x] `config.py`: `photo_dir = data_dir / "photos"`

### Task 3: API `api/photos.py` und `PersonOut.photo_url`

- [x] Tests zuerst (`test_photos.py`, über `client`):
  - `PUT /api/persons/{id}/photo` mit Bild-Body → 200, Antwort ist `PersonOut` mit `photo_url`
  - `GET …/photo?size=thumb` und `size=full` → Bild, `Content-Type` passend,
    `X-Content-Type-Options: nosniff`
  - `GET` ohne Foto → 404; unbekannte Person → 404
  - `DELETE …/photo` → 204, danach `photo_url` = `null`
  - `PUT` mit fremdem `Origin` → 403 (vorhandene Middleware greift auch hier)
  - `PUT /api/persons/{id}` (Personendaten) lässt das Foto unangetastet
- [x] Umsetzen. Body lesen mit Größenprüfung **beim Lesen** (`request.stream()`, Abbruch nach
  20 MB), nicht erst danach
- [x] `PersonOut.photo_url: str | None` – berechnet, z. B. `/api/persons/12/photo?v=<token>`
  (`PersonIn` bleibt ohne Foto-Feld → normales Speichern überschreibt es nie)
- [x] `services/persons.delete_person` löscht Fotodateien mit (Test)

### Task 4: Sicherung als ZIP, Seed, GEDCOM

- [x] `test_backup.py` anpassen: Ergebnis `stammbaum-YYYYmmdd-HHMMSS.zip` mit `stammbaum.db` und
  `photos/…`; DB im ZIP ist konsistent (SQLite-Backup-API in temporäre Datei, dann ins ZIP)
- [x] `services/backup.py` umbauen; Endpoint liefert `application/zip`
- [x] Frontend `lib/api/files.ts`: Dateiname/Typ der Sicherung prüfen (Test anpassen, falls nötig)
- [x] `seed.py --reset`: nach der Sicherung auch `photos/` leeren (Test)
- [x] GEDCOM-Export: bei Foto `1 OBJE` / `2 FILE photos/<datei>` / `3 FORM jpg|png|webp` (Test)
- [x] `uv run pytest`, `uv run ruff check .` grün

---

## Chunk 2: Foto (Frontend)

### Task 5: Karte und Formular

- [x] `types.ts`: `Person.photo_url: string | null`; `client.ts`: `uploadPhoto(id, file: Blob)`
  (PUT, `Content-Type: file.type`), `deletePhoto(id)` – Tests in `client.test.ts`
- [x] `format.ts`: `initials(person)` (z. B. „AS“, „?“ wenn leer) mit Test
- [x] `layout.ts`: `CARD_W` 180 → **250** (bei 230 wäre die Namenszeile neben dem Foto schmaler als
  heute – 250 hält die bisherige Textbreite). `truncate`-Längen in `PersonCard` anpassen
- [x] `PersonCard.svelte`: Kreis r = 28 bei (38, 40) mit `<clipPath>`; mit Foto `<image href=thumb>`,
  sonst Initialen auf gedämpftem Grund; Text ab x = 76
- [x] `PersonForm.svelte`: Fotobereich oben (nur für gespeicherte Personen): Bild (max. 200 px),
  „Foto wählen …“ (`<input type="file" accept="image/jpeg,image/png,image/webp">`),
  „Foto entfernen“; Größe > 20 MB schon im Browser abfangen; Fehler des Backends anzeigen
- [x] `labels.de.ts`: neue Texte
- [x] Im Browser prüfen: Upload JPEG/PNG, Hochformat-Handyfoto, Entfernen, ungültige Datei,
  Karte mit/ohne Foto, Screenshot

---

## Chunk 3: Zweige ein- und ausblenden

### Task 6: Sichtbarkeitsregel `lib/tree/collapse.ts`

**Problem:** Der Stammbaum ist ein Graph, kein Baum. Klappt man bei Opa die Nachkommen ein,
sollen auch die Partner der Kinder und deren Eltern verschwinden – aber nur, wenn sie nicht
anderweitig mit dem sichtbaren Rest verbunden sind.

**Regel (graphbasiert, ohne Sonderfälle):**
1. Knoten = Personen und Familien, Kanten = Partner–Familie und Familie–Kind.
2. Jedes Einklappen **schneidet Kanten**: *Nachkommen von P* schneidet alle Familie→Kind-Kanten der
   Familien, in denen P Partner ist; *Vorfahren von P* schneidet die Kanten von P zu seinen
   Herkunftsfamilien.
3. Nach dem Schneiden zerfällt der Graph in Teile. Jede Schnittkante zeigt von der Seite der
   klappenden Person zur abgeschnittenen Seite.
4. **Sichtbar sind die Teile ohne eingehende Schnittkante**; alle anderen sind verborgen
   (dadurch verschwinden auch verschachtelt eingeklappte Zweige korrekt).
5. Widersprüchliches Einklappen (Kreis, z. B. Opa-Nachkommen + Vater-Vorfahren): Der Teil mit der
   **zuletzt geklappten Person** bleibt sichtbar.
6. Verbindet ein zweiter Weg die Seiten (z. B. Heirat unter Cousins), verbirgt der Schnitt nichts –
   dann zeigt der Schalter „+0“. Das ist ehrlich und wird nicht weiter behandelt.

- [x] Tests zuerst mit der Testfamilie (`lib/test/testFamily.ts`) und kleinen Hand-Graphen:
  - nichts eingeklappt → alles sichtbar
  - Nachkommen von Opa → Kinder, Enkel und eingeheiratete Partner samt deren Eltern verborgen;
    Oma bleibt sichtbar
  - Vorfahren einer Eingeheirateten → ihre Eltern und Geschwister verborgen, Ehepartner und
    Kinder sichtbar
  - verschachtelt (Opa + Vater eingeklappt) → alles unterhalb verborgen
  - Kreis → zuletzt geklappte Person gewinnt
  - Cousin-Ehe → „+0“, nichts verborgen
  - `hiddenCount` je Schalter; `canCollapse` (hat Eltern / hat Kinder)
  - `reveal(state, personId)` öffnet so wenige Schalter wie nötig, bis die Person sichtbar ist
- [x] Umsetzen: `visibleTree(tree, state) -> { tree: Tree; hiddenCount: Map<string, number> }`,
  `reveal(...)`. Ausgabe ist ein gefilterter `Tree` → Layout und Linien bleiben unverändert.

### Task 7: Zustand merken `lib/collapseStore.ts`

- [x] Tests zuerst: `{ up: number[]; down: number[]; order: string[] }` (Reihenfolge für Regel 5);
  speichern/laden unter `stammbaum.collapsed`; IDs, die es nicht mehr gibt, beim Laden entfernen;
  kaputtes JSON oder gesperrter Speicher → leerer Zustand statt Absturz (`try/catch`)
- [x] Umsetzen

### Task 8: Schalter auf der Karte

- [x] `PersonCard.svelte`: kleine runde Schalter rechts auf der oberen bzw. unteren Kante
  (nicht mittig – dort setzen die Verbindungslinien an); nur sichtbar, wenn es Eltern bzw.
  Kinder gibt; eingeklappt „+n“ statt „−“. Klick/Enter löst kein Auswählen der Karte aus
- [x] `TreeView.svelte`: Ereignisse `ontoggle(personId, 'up' | 'down')` durchreichen
- [x] `App.svelte`: Zustand halten, `visibleTree` vor `elkLayout`, Zustand speichern
- [x] Werkzeugleiste: „Alle Zweige einblenden“ (nur aktiv, wenn etwas eingeklappt ist)
- [x] Im Browser prüfen: Einklappen/Aufklappen an mehreren Stellen, Neuladen behält den Zustand,
  Löschen einer eingeklappten Person, Screenshot.
  **Bekannt:** ELK ordnet nach jedem Klappen neu an (siehe design.md) – Behebung in Phase 3

---

## Chunk 4: Suche

### Task 9: `lib/search.ts`

- [x] Tests zuerst:
  - `normalize`: Kleinschreibung, Akzente weg (`NFD` + Kombinationszeichen entfernen),
    „ß“ → „ss“, „ä/ö/ü“ → „a/o/u“ (damit „Muller“ und „Müller“ einander finden; „Mueller“ findet
    „Müller“ **nicht** – bewusst, sonst zu viele Fehltreffer)
  - mehrere Wörter: jedes muss irgendwo in Vorname/Nachname/Geburtsname/Titel vorkommen
  - Rangfolge: Wortanfang vor Wortmitte, dann alphabetisch (Nachname, Vorname), höchstens 10
  - leere Eingabe → keine Treffer
- [x] Umsetzen: `searchPersons(persons, query) -> Person[]`

### Task 10: Suchfeld und Springen

- [x] `panzoom.ts`: `centerOn(view, point, viewport, minScale = 0.8)` mit Test
- [x] `SearchBox.svelte` in der Werkzeugleiste: Trefferliste mit Name + Lebensdaten; Tastatur:
  ↑/↓, Enter, Esc; `Strg+F` setzt den Fokus ins Suchfeld (die Browsersuche hilft auf der
  Zeichenfläche wenig und fehlt im späteren pywebview-Fenster ohnehin)
- [x] Bei Auswahl: `reveal` → Person auswählen → **nach** dem neuen Layout zentrieren
  (`pendingFocus` in `App.svelte`, eingelöst im Layout-Effekt) → kurzes Aufleuchten der Karte
- [x] Barrierefreiheit: `role="combobox"` / `listbox`, `aria-activedescendant`
- [x] Im Browser prüfen: Treffer in eingeklapptem Zweig, Umlaute, keine Treffer, Screenshot

---

## Chunk 5: Abschluss

### Task 11: Doku und Gesamtprüfung

- [x] `docs/design.md`: Abschnitte Fotos (Ablage, Sicherheitsregeln, ZIP-Sicherung),
  Ein-/Ausblenden (Regel aus Task 6), Suche
- [x] `ROADMAP.md`: drei Phase-2-Punkte abhaken, Plan 3 verlinken
- [x] README: Sicherung ist jetzt ZIP
- [x] `uv run pytest`, `uv run ruff check .`, `npm run check`, `npm test`, `npm run build`
- [x] Gesamttest im Browser mit `seed --reset`, Screenshots für den Nutzer
- [ ] Commit erst nach Freigabe

---

## Abweichungen bei der Umsetzung (2026-11-10)

- „+n“ steht nur am Schalter der Karte, nicht zusätzlich am Familien-Knotenpunkt – der Schalter
  sitzt direkt daneben, eine zweite Anzeige brachte keinen Mehrwert.
- Foto-Aktionen im Formular sind gesperrt, solange ungespeicherte Änderungen vorliegen (der
  Upload lädt den Baum neu und würde sie sonst verwerfen).
- Klapp-Schalter nach der Sichtprüfung vergrößert (22 px) und mit hellem Rand versehen – vorher
  verschwammen sie mit dem Auswahlrahmen.
- Suchfeld: Zentrieren erst nach dem Einblenden der Seitenleiste (sonst lag die Karte daneben).
- **Nachtrag (Nutzerwunsch nach Test mit KI-Porträts):** Bildausschnitt fürs Vorschaubild
  wählbar – Migration `a8d1eb423244` (drei Spalten), `PUT /api/persons/{id}/photo/crop`,
  `lib/crop.ts` + `CropEditor.svelte`. Startausschnitt jetzt 2/3 der kürzeren Seite, oben statt
  mittig. Das Formular zeigt das zugeschnittene Vorschaubild, Klick öffnet das Original.

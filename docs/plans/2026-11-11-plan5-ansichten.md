# Plan 5: Ansichten mit gespeicherten Positionen und freiem Verschieben

> **Für ausführende Agenten:** Mit `executing-plans` umsetzen. Schritte sind Checkboxen (`- [x]`).
> **Commits und Pushes nur nach Freigabe durch den Nutzer** (CLAUDE.md).

**Ziel:** Der Baum springt nicht mehr bei jeder Änderung. Karten lassen sich frei verschieben, und es
gibt mehrere benannte Ansichten mit eigener Anordnung.

**Zuschnitt (Nutzer, 2026-11-11):** Plan 5 = gespeicherte Positionen + freies Verschieben
einzelner Karten. Gruppen, freie Texte, Hintergrundbild und Bildexport folgen in Plan 6.

**Entscheidungen des Nutzers (2026-11-11):**

| Thema | Entscheidung |
|---|---|
| Positionen | **Alles fest:** Beim ersten Anzeigen werden die ELK-Positionen *aller* Personen gespeichert, danach bleibt alles stehen. Neue Personen bekommen automatisch einen freien Platz neben einem Verwandten. Knopf **„Neu anordnen“** lässt ELK alles neu setzen |
| Ansichten | **Mehrere, benannt** (z. B. „Ganzer Baum“, „Familie Müller“). Jede hat eigene Positionen, eigenen Klapp-Zustand und eine eigene Darstellung (Klassisch/Äste). Anlegen, umbenennen, duplizieren, löschen |
| Verschieben | Karte ziehen = verschieben, Hintergrund ziehen = Ansicht schieben, kurzer Klick = Bearbeiten (wie bisher). **Einrasten am 10-px-Raster**, mit gehaltener Alt-Taste frei. **Strg+Z / Strg+Y** für Verschiebungen und „Neu anordnen“ (nur für die laufende Sitzung) |
| Speichern | **Automatisch** beim Loslassen der Karte, kein Speichern-Knopf |

**Technische Festlegungen (ohne eigene Rückfrage, im Sinne der Entscheidungen):**

- **Speicherort:** eigene Tabellen `view` und `view_position` statt JSON in `setting`. Mit
  Fremdschlüssel und `ON DELETE CASCADE` verschwinden die Positionen gelöschter Personen von selbst.
- **Gespeichert wird je Person** `x`, `y` und `generation`. Die Generation steuert die Astbreite;
  nach freiem Verschieben lässt sie sich nicht mehr aus der Zeile ablesen. ELK liefert sie beim
  Anordnen, neue Personen erben sie vom Verwandten (Kind +1, Partner gleich, Elternteil −1).
- **Familien-Knotenpunkte werden nicht gespeichert**, sondern aus den Partnern berechnet (Mitte
  zwischen den Partnern, halber Ebenenabstand unter bzw. bei Ästen über ihnen). So folgen die Linien
  jeder verschobenen Karte. Das Bild weicht dadurch leicht vom bisherigen ELK-Bild ab.
- **ELK rechnet immer über den ganzen Baum**, nicht nur über den sichtbaren Teil. Ein- und
  Ausklappen blendet dann nur Karten aus, ohne dass sich etwas verschiebt.
- **Darstellung wechseln** (Klassisch ↔ Äste) spiegelt die Positionen senkrecht, denn die
  Richtungen sind entgegengesetzt. Die eigene Anordnung bleibt dabei erhalten.
- **Farben bleiben global** je Darstellung (Plan 4). Die Wahl der Darstellung wandert aus
  `appearance` in die Ansicht.
- **Zuletzt geöffnete Ansicht** merkt sich der Browser (localStorage), sonst gilt die erste.
- **Klapp-Zustand** wandert aus dem localStorage in die Ansicht (DB). Der bisherige localStorage-Stand
  wird nicht übernommen: Der Baum startet nach dem Update einmal ganz ausgeklappt.

**Konventionen:** wie Plan 2–4. Bezeichner englisch, Kommentare/UI deutsch, Texte in
`labels.de.ts`, Logik in `.ts` mit Vitest-Tests, Komponenten dünn und im Browser geprüft. Backend
testgetrieben (pytest). Stand vorher: 143 pytest, 99 vitest.

---

## Dateistruktur (neu bzw. geändert)

```
backend/
├── migrations/versions/…_view.py     # NEU: Tabellen view, view_position
└── stammbaum/
    ├── db/models.py                  # + View, ViewPosition
    ├── schemas.py                    # + ViewOut/ViewCreate/ViewUpdate/PositionIn; Appearance ohne style
    ├── services/views.py             # NEU
    ├── api/views.py                  # NEU: /api/views …
    └── main.py                       # Router einbinden
backend/tests/test_views.py (NEU), test_settings.py (angepasst)
frontend/src/
├── lib/api/views.ts                  # NEU
├── lib/tree/positions.ts             # NEU: ELK→Positionen, Platz für Neue, Layout bauen, Raster, Spiegeln (+ Test)
├── lib/history.ts                    # NEU: Rückgängig/Wiederholen (+ Test)
├── lib/tree/layout.ts                # Layout mit Ursprung (x, y) für freie Koordinaten
├── lib/tree/panzoom.ts               # fitToView berücksichtigt den Ursprung (+ Test)
├── lib/theme/styles.ts               # Appearance ohne style
├── lib/collapseStore.ts              # ENTFÄLLT (Klapp-Zustand jetzt in der Ansicht)
├── lib/types.ts, labels.de.ts
└── components/
    ├── ViewsPanel.svelte             # NEU: Ansichten verwalten
    ├── TreeView.svelte               # Karten ziehen
    ├── PersonCard.svelte             # data-person-id am Wurzelelement
    ├── AppearancePanel.svelte        # Darstellung gilt für die aktuelle Ansicht
    ├── Toolbar.svelte, App.svelte
```

---

## Task 1: Backend – Tabellen und Migration

- [x] Test: Eine Person mit Position löschen → Position ist weg (Cascade). Eine Ansicht löschen →
      ihre Positionen sind weg
- [x] `View(id, name: str(100), style: str(20), collapse: JSON, sort: int)`
- [x] `ViewPosition(view_id FK cascade, person_id FK cascade, x: float, y: float, generation: int)`,
      PK `(view_id, person_id)`
- [x] Alembic-Migration erzeugen (`uv run alembic revision --autogenerate -m view`), prüfen,
      `test_migrations` läuft weiter

## Task 2: Backend – Ansichten-API

- [x] Tests (`test_views.py`):
  - `GET /api/views` legt bei leerer Tabelle automatisch „Ganzer Baum“ an. Die Darstellung übernimmt
    sie aus dem alten `appearance.style`, falls vorhanden, sonst `classic`. Antwort: Liste
    `{id, name, style, collapse}` nach `sort`
  - `GET /api/views/{id}` → zusätzlich `positions: [{person_id, x, y, generation}]`; unbekannt → 404
  - `POST /api/views {name, style, copy_from?}` → 201. Mit `copy_from` werden Positionen und
    Klapp-Zustand kopiert
  - `PATCH /api/views/{id} {name?, style?, collapse?}`. Leerer Name → 422
  - `DELETE /api/views/{id}` → 204. Die letzte Ansicht ist nicht löschbar → 422 mit eigenem Code
  - `PUT /api/views/{id}/positions [{person_id, x, y, generation}, …]` setzt die genannten
    Positionen (anlegen oder überschreiben), andere bleiben. Unbekannte Person → 422
  - Validierung: `style` nur `classic`/`branches`, `collapse` = `{up: int[], down: int[], order: str[]}`
  - Sicherungs-ZIP enthält die Ansichten (ein Test wie bei `appearance`)
- [x] `Appearance` ohne `style`. Alte gespeicherte Werte mit `style` lesen sich weiter (Feld wird
      ignoriert). `test_settings.py` anpassen
- [x] `services/views.py`, `api/views.py`, Router in `main.py`

## Task 3: Frontend – Positionen als reine Logik

Alles in `lib/tree/positions.ts`, testgetrieben. Typ `Positions = Map<number, {x, y, generation}>`.

- [x] `fromLayout(layout)` → Positions (aus dem ELK-Ergebnis über den **ganzen** Baum)
- [x] `placeMissing(tree, positions, styleLayout)` → nur die Positionen fehlender Personen:
  - Partner mit Position → rechts daneben, gleiche Höhe und Generation
  - sonst Elternteil mit Position → eine Ebene unter (Äste: über) den Eltern, Generation +1
  - sonst Kind mit Position → eine Ebene über (Äste: unter) dem Kind, Generation −1
  - sonst rechts neben allem in der obersten Reihe
  - Ist der Platz belegt (Überlappung mit einer Karte), schrittweise um `CARD_W + 30` nach rechts.
    Mehrere neue Personen nacheinander, damit sie sich nicht gegenseitig überdecken
  - Tests: jede Regel einzeln, Überlappung, zwei Neue gleichzeitig, Ergebnis am Raster
- [x] `buildLayout(visibleTree, positions, styleLayout)` → `Layout`:
  - Personen ohne Position werden ausgelassen (kommt nur kurz vor dem Platzieren vor)
  - Knotenpunkt je Familie: x = Mitte der Partner-Karten. y = halber Ebenenabstand unter der
    tieferen Partnerkarte (Äste: über der höheren). Ohne sichtbaren Partner: über (Äste: unter) den
    Kindern. Ohne beides: kein Knotenpunkt
  - Ursprung und Größe = umschließendes Rechteck aller Karten plus `MARGIN`
  - Tests: Knotenpunkt beider Richtungen, Familie mit einem Partner, Rechteck bei negativen
    Koordinaten
- [x] `snap(value, grid = 10)` und `flip(positions)` (senkrecht spiegeln um die Mitte, Generation
      bleibt). Tests
- [x] `Layout` bekommt `x`, `y` (Ursprung); `elkLayout` liefert `0, 0`. `fitToView` nutzt den
      Ursprung. Test in `panzoom.test.ts`. `edges.ts` bleibt unverändert, die Tests laufen weiter

## Task 4: Frontend – Rückgängig

- [x] `lib/history.ts`: `createHistory()` mit `push({before, after})`, `undo()`, `redo()`, `clear()`.
      Einträge sind Teil-Positionen (`Positions`). Rückgängig = `before` einmischen, Wiederholen =
      `after`. Neues `push` löscht die Redo-Liste, höchstens 100 Einträge
- [x] Tests: undo/redo-Folge, push nach undo, leere Stapel, Obergrenze

## Task 5: Frontend – Ansichten einbinden

- [x] `lib/api/views.ts`: `listViews`, `getView`, `createView`, `updateView`, `deleteView`,
      `savePositions`. Typen in `types.ts`
- [x] `App.svelte`:
  - Beim Start Baum, Farben und Ansichten laden. Aktive Ansicht = gemerkte ID (localStorage) oder
    die erste
  - `positions` als Zustand, `layout = $derived(buildLayout(visibility.tree, positions, …))`,
    synchron. ELK läuft nur noch, wenn die Ansicht keine Positionen hat, und bei „Neu anordnen“
  - Nach jedem `reload`: fehlende Personen mit `placeMissing` platzieren und speichern (ohne
    Rückgängig-Eintrag)
  - Klapp-Zustand kommt aus der Ansicht, Änderungen gehen per `updateView` an das Backend.
    `collapseStore.ts` und sein Test entfallen
  - Ansicht wechseln: Positionen laden, Verlauf leeren, einpassen
  - Speichern schlägt fehl → Fehler im Banner, Positionen neu vom Backend laden
- [x] `Toolbar.svelte`: Auswahlliste der Ansichten, Knöpfe „Ansichten“ (öffnet das Panel) und
      „Neu anordnen“
- [x] `ViewsPanel.svelte`: Liste mit Namensfeld (speichert beim Verlassen), „Duplizieren“,
      „Löschen“ (mit Rückfrage, bei der letzten Ansicht deaktiviert), „Neue Ansicht“ (ELK-Anordnung,
      Darstellung der aktuellen Ansicht)
- [x] `AppearancePanel.svelte`: Die Darstellungswahl ändert die aktuelle Ansicht (`flip` der
      Positionen + `updateView` + `savePositions`), die Farben bleiben wie bisher in `appearance`

## Task 6: Frontend – Karten verschieben

- [x] `PersonCard.svelte`: `data-person-id` am Wurzel-`<g>`
- [x] `TreeView.svelte`: `pointerdown` auf einer Karte (`closest('[data-person-id]')`) → nach der
      4-px-Schwelle wird die Karte gezogen statt der Ansicht. Weltverschiebung = Bildschirmweg /
      `scale`. Neue Position = Startposition + Weg, gerastet mit `snap`, außer bei gedrückter
      Alt-Taste. `setPointerCapture`, damit das Ziehen am Rand nicht abreißt
- [x] Neue Props `ondragmove(id, x, y)` (laufend, App setzt `positions` → Linien folgen sofort) und
      `ondragend(id, from, to)` (App: Verlaufseintrag + `savePositions`). Klick nach dem Ziehen wird
      wie bisher unterdrückt. Cursor `move` über Karten
- [x] Strg+Z / Strg+Y (auch Strg+Umschalt+Z) in `App.svelte`. **Nicht**, wenn der Fokus in einem
      Eingabefeld liegt, denn dort gehört Strg+Z dem Feld
- [x] „Neu anordnen“: ELK über den ganzen Baum, Verlaufseintrag mit allen alten Positionen,
      speichern, einpassen

## Task 7: Im Browser prüfen

- [x] Testfamilie: erste Anzeige wie bisher, dann Karte ziehen (Linien folgen, rastet ein, Alt =
      frei). Neu laden → Position bleibt
- [x] Person hinzufügen (Kind, Partner, Eltern) → nichts anderes bewegt sich, die neue Karte liegt
      frei und neben dem Verwandten
- [x] Zweig ein- und ausklappen → keine anderen Karten springen
- [x] Strg+Z/Strg+Y für Verschieben und Neu anordnen; Strg+Z im Namensfeld bleibt beim Feld
- [x] Ansichten: anlegen, duplizieren, umbenennen, löschen, wechseln (eigene Positionen, eigener
      Klapp-Zustand, eigene Darstellung); Wechsel Klassisch ↔ Äste spiegelt die Anordnung
- [x] Person löschen → keine Fehler, Position verschwindet
- [x] Server-Neustart → alles bleibt erhalten. Screenshots für den Nutzer

## Task 8: Kontrollpunkt mit dem Nutzer

- [ ] Ziehen, Einrasten und das Platzieren neuer Personen zeigen. Schwächen offen benennen
      (z. B. Linien, wenn ein Kind über die Eltern gezogen wird). Nachbesserungen nach Wunsch

## Task 9: Doku

- [x] `docs/design.md`: Abschnitt zu Layout/ELK um gespeicherte Positionen, abgeleitete
      Knotenpunkte und das Spiegeln ergänzen; Klapp-Zustand jetzt in der Ansicht
- [x] `ROADMAP.md`: „Ansichten mit gespeicherten Positionen“ und „Freies Verschieben“ (einzelne
      Karten) abhaken; Gruppen bleiben offen für Plan 6
- [x] Abweichungen vom Plan hier unten festhalten

---

## Bekannte Grenzen / bewusst offen

- Rückgängig gilt nur für Positionen und nur in der laufenden Sitzung, nicht für Personendaten.
- Linien bleiben einfache Formen. Wird ein Kind über seine Eltern gezogen, laufen sie unschön
  (keine Linienführung um Karten herum).
- `seed --reset` setzt auch die Ansichten zurück (sie stecken im Sicherungs-ZIP davor).
- Gruppen verschieben, freie Texte, Hintergrundbild und Bildexport folgen in Plan 6.

## Abweichungen

- **Freier Platz für neue Personen:** abwechselnd rechts und links statt nur nach rechts. Im
  Browsertest landete ein neues Kind sonst ganz außen (die Kinderreihe war nach rechts dicht belegt).
- **Knotenpunkt senkrecht in der Mitte zwischen Eltern und Kindern** statt fest einen halben
  Ebenenabstand unter den Eltern. Fester Abstand nur noch ohne Kinder oder wenn ein Kind nicht
  zwischen den Generationen liegt. Grund: Nach dem Spiegeln (andere Abstände) saß der Knotenpunkt
  sonst fast auf den Kindern.
- **Spiegeln streckt/staucht** die senkrechten Abstände auf den Ebenenabstand der neuen Darstellung
  (`flip(positions, factor)`, Verhältnis der `rowStep`-Werte). Ohne das waren die Äste nach dem
  Wechsel von Klassisch gedrängt.
- **Positionen-API:** `PUT /api/views/{id}/positions` liefert 204 ohne Inhalt; `POST` und `GET` einer
  Ansicht liefern die Positionen mit (`ViewDetail`), `GET /api/views` und `PATCH` ohne.
- Neue Hilfsfunktionen `toPositions`, `toList`, `merge` in `positions.ts` (API-Liste ↔ Map).
- Rename im Ansichten-Panel wechselt beim Anklicken des Namensfelds auf diese Ansicht.
- **Nachbesserungen nach dem Kontrollpunkt (Nutzer, 2026-11-11):**
  - Ziehen markierte Text auf den Karten → `user-select: none` auf der Zeichenfläche.
  - Mini-Stufe in der Kindlinie (Knotenpunkt mittig zwischen den Eltern, Kind auf dem Raster) →
    unter 10 px Versatz läuft die Linie gerade (`familyPaths`).
  - Nach dem Löschen des einzigen Elternteils blieb eine leere Familie samt Linie stehen →
    Familien ohne Partner mit höchstens einem Kind werden beim Löschen einer Person mitgelöscht
    (`remove_empty_families`); Datenmigration `6290a74c0837` räumt den Bestand auf. Mit zwei oder
    mehr Kindern bleibt die Familie (Geschwister, Eltern unbekannt). Entscheidung des Nutzers.
  - Überlagerte Kindlinien zweier Familien in einer Reihe (Ernst wirkte wie das Kind von „Vater
    Lindner“) → eigene Spur je Familie bei Überlappung; Anschluss rückt neben einen fremden
    Knotenpunkt darüber. Entscheidung des Nutzers („Eigene Höhe je Familie“).
  - Knopf „Ansicht einpassen“ heißt jetzt „Alles zeigen“ (Verwechslung mit gespeicherten Ansichten).
  - Benutzeranleitung `docs/anleitung.md` angelegt (Den Stammbaum lesen, Navigieren, Ansichten).
- Tests zum Abschluss von Plan 5 (vor den Nachbesserungen): 160 pytest, 123 vitest. Alt-Ziehen (frei) nur im Code geprüft, nicht im Browser
  (das Testwerkzeug zieht ohne Zusatztaste).

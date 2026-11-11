# Plan 4: Darstellung – Farben, „Baum mit Ästen“, pywebview-Fenster

> **Für ausführende Agenten:** Mit `executing-plans` umsetzen. Schritte sind Checkboxen (`- [ ]`).
> **Commits und Pushes nur nach Freigabe durch den Nutzer** (CLAUDE.md). Neues Paket (Task 7)
> vorher ankündigen.

**Ziel:** Rest von Phase 2: Farben im Baum editierbar, eine zweite Darstellung „Baum mit Ästen“ und
ein natives Programmfenster (pywebview) zum Ausprobieren, in dem auch Sicherung und Export
funktionieren.

**Zuschnitt (Nutzer, 2026-11-10/11):** Plan 4 = Farben + Darstellungen + pywebview.
„Verspielt“ wird **zurückgestellt**, bis Klassisch und Äste zu sehen sind. Das Theme-System dieses
Plans macht das spätere Nachrüsten billig.

**Entscheidungen des Nutzers (2026-11-11):**

| Thema | Entscheidung |
|---|---|
| Konzept | Jede **Darstellung** (Form) bringt Standardfarben mit; die **Farben** lassen sich je Darstellung anpassen und auf Standard zurücksetzen |
| Speicherort | **Backend/Datenbank** (Tabelle `setting`): Die Einstellungen sind im Sicherungs-ZIP enthalten und gelten in Browser und pywebview-Fenster gleichermaßen. Phase 3 baut darauf auf |
| Baum mit Ästen | **Umgedreht:** Die älteste Generation steht unten, die Nachkommen wachsen nach oben. Geschwungene Astlinien, unten dicker, oben dünner. Braun/grüne Standardfarben, Blattform der Karten. Kein gezeichneter Stamm, keine Krone |
| Verspielt | später |
| Farb-UI | Toolbar-Knopf „Darstellung“ öffnet das rechte Panel: Auswahl der Darstellung, 8 feste Farbfelder (Farbwähler des Browsers), Zurücksetzen. Änderungen sind sofort sichtbar und werden beim Loslassen gespeichert |
| pywebview | Startbefehl `stammbaum-fenster` mit freiem Port; Sicherung und GEDCOM-Export im Fenster über einen nativen „Speichern unter“-Dialog |

**Tech-Stack-Änderung:** **pywebview** als *optionale* Abhängigkeit (Extra `fenster`). Unter
Windows 11 nutzt es das vorinstallierte Edge WebView2, es kommt also keine weitere Software hinzu.
Der normale Browserbetrieb braucht pywebview nicht.

**Konventionen:** wie Plan 2/3. Bezeichner englisch, Kommentare/UI deutsch, Texte in
`labels.de.ts`, Logik in `.ts` mit Vitest-Tests, Komponenten dünn und im Browser geprüft. Backend
testgetrieben (pytest).

---

## Dateistruktur (neu bzw. geändert)

```
backend/
├── pyproject.toml                  # + Extra "fenster" (pywebview), Script stammbaum-fenster
├── migrations/versions/…_setting.py  # NEU: Tabelle setting (key, value JSON)
└── stammbaum/
    ├── db/models.py                # + Setting
    ├── schemas.py                  # + Appearance (style, colors je Darstellung)
    ├── services/settings.py        # NEU: Darstellung lesen/speichern
    ├── api/settings.py             # NEU: GET/PUT /api/settings/appearance
    ├── api/files.py                # + GET /api/capabilities, POST /api/files/save
    ├── main.py                     # create_app(…, save_dialog=None)
    └── window.py                   # NEU: Server-Thread + pywebview-Fenster
backend/tests/test_settings.py, test_files_save.py (NEU)
frontend/src/
├── lib/theme/styles.ts             # NEU: Darstellungen, Farbfelder, Standardfarben (+ Test)
├── lib/api/settings.ts             # NEU: getAppearance / saveAppearance
├── lib/api/files.ts                # Download ↔ nativer Dialog je nach capabilities
├── lib/tree/elkLayout.ts           # + Richtung DOWN/UP, Generation ab Ältesten (+ Test)
├── lib/tree/edges.ts               # + Astlinien (Bezier, Breite je Generation) (+ Test)
├── lib/types.ts, labels.de.ts
└── components/
    ├── AppearancePanel.svelte      # NEU
    ├── TreeView.svelte             # Linien/Knotenpunkte je Darstellung
    ├── PersonCard.svelte           # Kartenform je Darstellung, Klapp-Schalter gespiegelt
    ├── Toolbar.svelte, App.svelte
```

---

## Task 1: Backend – Einstellungen speichern

Allgemeine Schlüssel-Wert-Tabelle statt einer Spalte pro Einstellung: Phase 3 (gespeicherte
Ansichten) und spätere Optionen brauchen keine weitere Migration für Kleinkram.

- [ ] Test: `GET /api/settings/appearance` liefert ohne gespeicherten Wert den Standard
      `{"style": "classic", "colors": {}}`
- [ ] Test: `PUT` speichert, `GET` liefert dasselbe zurück. Nur **Abweichungen** vom Standard
      werden gespeichert (`colors: {"branches": {"edge": "#5a3e2b"}}`)
- [ ] Test: Validierung → 422 bei unbekannter Darstellung, unbekanntem Farbfeld und Farbe nicht im
      Format `#rrggbb` (Großbuchstaben werden zu Kleinbuchstaben normalisiert)
- [ ] Test: Die Sicherung (ZIP) enthält die Einstellung (ergibt sich aus der DB, ein Test sichert es ab)
- [ ] Modell `Setting(key: str PK, value: JSON)`, Alembic-Migration
- [ ] `schemas.Appearance`: `style: Literal["classic", "branches"]`,
      `colors: dict[StyleId, dict[ColorSlot, HexColor]]`. Die Liste der Farbfelder steht im Backend
      und im Frontend; ein Test im Frontend prüft, dass beide übereinstimmen (Task 2)
- [ ] `services/settings.py`, `api/settings.py`, Router in `main.py` einbinden

## Task 2: Frontend – Theme-Modul

- [ ] `lib/theme/styles.ts`:
  - `STYLES = ['classic', 'branches']`, `COLOR_SLOTS` = 8 Felder mit CSS-Variable:
    `background`→`--bg`, `card`→`--card-fill`, `cardMale`→`--card-male`,
    `cardFemale`→`--card-female`, `cardStroke`→`--card-stroke`, `edge`→`--edge`,
    `selected`→`--selected`, `text`→`--text`
  - `DEFAULT_COLORS[style]`: Klassisch = heutige Werte aus `app.css`; Äste = Braun (Linien, Rahmen),
    Grüntöne (Karten), heller Pergament-Hintergrund
  - `resolveColors(style, overrides)` → vollständiger Farbsatz
  - `cssVars(colors)` → `{ '--bg': …, … }`
  - `withColor` / `resetStyle` (reine Funktionen, liefern neues `Appearance`)
- [ ] Tests dafür. Die Feldnamen müssen genau denen des Backends entsprechen (`schemas.py`)
- [ ] `lib/api/settings.ts`: `getAppearance`, `saveAppearance`
- [ ] `App.svelte`: Appearance beim Start laden. Die CSS-Variablen per `$effect` auf
      `document.documentElement` setzen, damit Toolbar, Panel und Baum dieselben Farben nutzen.
      Bei Ladefehler mit Klassisch weiterarbeiten und den Fehler im Banner zeigen

## Task 3: Darstellungs-Panel

- [ ] Toolbar-Knopf „Darstellung“ → `selection = { kind: 'appearance' }`
- [ ] `AppearancePanel.svelte`: Radiobuttons Klassisch / Baum mit Ästen und 8 Zeilen
      `<input type="color">`. Mit `oninput` wird nur lokal und sofort sichtbar geändert, mit
      `onchange` (Wähler geschlossen) wird gespeichert. Daneben „Auf Standard zurücksetzen“ für die
      aktuelle Darstellung. Abweichende Felder bekommen eine kleine Markierung
- [ ] Speichern schlägt fehl → letzter gespeicherter Stand wird wiederhergestellt, Fehler im Banner
- [ ] Texte in `labels.de.ts`

## Task 4: Layout-Richtung

- [ ] Test: `elkLayout(tree, { direction: 'UP' })`: Eltern liegen **unter** ihren Kindern
      (größeres y), Familien-Knotenpunkt zwischen beiden
- [ ] Test: `generation` zählt in beiden Richtungen ab der ältesten Generation (0 = älteste)
- [ ] `elkLayout(tree, options?)` mit `direction: 'DOWN' | 'UP'` (Standard DOWN). Die Darstellung
      legt die Richtung fest (`STYLE_LAYOUT[style]`)
- [ ] `App.svelte`: Das Layout hängt jetzt auch vom Stil ab. Wechselt der Stil, wird neu
      gerechnet und eingepasst

## Task 5: Astlinien und Kartenform

- [ ] Test: `branchPaths(tree, layout, direction)` liefert pro Verbindung einen geschwungenen Pfad
      (kubische Bezier-Kurve, `C`) von der **Oberkante** des Elternteils zum Knotenpunkt und vom
      Knotenpunkt zur **Unterkante** des Kindes
- [ ] Test: Die Linienbreite nimmt mit der Generation ab (älteste Generation am dicksten, Minimum
      bleibt sichtbar)
- [ ] Test: `familyPaths` (Klassisch) bleibt unverändert, die bestehenden Tests laufen weiter
- [ ] `EdgePath` bekommt optional `width`. `TreeView` wählt die Funktion nach Darstellung,
      Knotenpunkt bei Ästen als „Astgabel“ (gefüllter Kreis in Linienfarbe)
- [ ] `PersonCard`: Bei Ästen Blattform (Pfad mit großen Rundungen links oben und rechts unten statt
      `rect rx=8`). Die Klapp-Schalter werden **gespiegelt**: „Vorfahren“ unten, „Nachkommen“ oben
- [ ] Im Browser prüfen: Testfamilie in beiden Darstellungen, Klappen, Suche/Springen, Farben ändern
      und zurücksetzen, Neustart des Servers → Einstellungen bleiben erhalten. Screenshots für den
      Nutzer

## Task 6: Kontrollpunkt mit dem Nutzer

- [ ] Beide Darstellungen zeigen, Eindrücke und Schwächen offen benennen (z. B. Lesbarkeit der
      Blattkarten, Linienbreiten bei 4 Generationen). Nachbesserungen nach Wunsch, bevor pywebview
      folgt

## Task 7: pywebview-Fenster

**Vorher ankündigen:** neues Paket `pywebview` (optional).

- [ ] `pyproject.toml`: `[project.optional-dependencies] fenster = ["pywebview>=…"]`,
      `[project.scripts] stammbaum-fenster = "stammbaum.window:main"`. Start:
      `uv run --extra fenster stammbaum-fenster`
- [ ] **Kurzer Spike (vor TDD):** Lässt sich `window.create_file_dialog(SAVE_DIALOG, …)` aus einem
      FastAPI-Worker-Thread aufrufen und blockiert er bis zur Auswahl? Ergebnis in design.md
      festhalten. Falls nein: Dialog per `webview`-Hauptthread-Aufruf weiterreichen
- [ ] Test (mit Fake-Dialog): `GET /api/capabilities` → `{"native_save_dialog": false}` im
      Browserbetrieb, `true` bei `create_app(save_dialog=fake)`
- [ ] Test: `POST /api/files/save {"kind": "gedcom" | "backup"}` ohne Dialog → 404. Mit Dialog: Die
      Datei landet am gewählten Pfad, Antwort `{"saved": "<Dateiname>"}`. Bei Abbruch
      `{"saved": null}`, und es wird nichts geschrieben
- [ ] **Sicherheit:** Der Zielpfad kommt *ausschließlich* aus dem nativen Dialog, nie aus der
      Anfrage. Der Endpunkt existiert nur, wenn ein Dialog übergeben wurde. Die Origin-Prüfung gilt
      wie für alle POSTs
- [ ] `window.py`: freien Port ermitteln (Socket an Port 0 binden), uvicorn-`Server` im
      Hintergrund-Thread starten, auf `/api/health` warten, Fenster öffnen. Beim Schließen des
      Fensters `server.should_exit = True`. Der Host bleibt 127.0.0.1, damit greift der bestehende
      Host-/Origin-Schutz unverändert
- [ ] `lib/api/files.ts`: einmal `capabilities` abfragen. Bei nativem Dialog `POST /api/files/save`
      und Meldung „Gespeichert als …“, sonst Download wie bisher. Test für die Auswahl-Logik
- [ ] Manuell prüfen: Fenster starten, Baum bearbeiten, Foto hochladen, Darstellung wechseln
      (bleibt nach Neustart), Sicherung und Export über den Dialog, Abbrechen im Dialog, Fenster
      schließen beendet den Prozess

## Task 8: Doku

- [ ] `docs/design.md`: Abschnitt 6 um Theme-Konzept (Darstellung ↔ Farben, Speicherung, Richtung
      UP für Äste) ergänzen; Abschnitt zu Option D um den Startweg, den Save-Dialog und das
      Spike-Ergebnis ergänzen
- [ ] `ROADMAP.md`: Farben, Darstellungen (mit Hinweis „Verspielt“ später) und pywebview abhaken;
      „Verspielt“ als eigenen offenen Punkt aufnehmen
- [ ] `README.md`: Startbefehl für das Fenster
- [ ] Abweichungen vom Plan hier unten festhalten

---

## Bekannte Grenzen / bewusst offen

- `seed --reset` legt eine frische Datenbank an. Damit sind auch die Darstellungs-Einstellungen
  zurückgesetzt (sie stecken im Sicherungs-ZIP davor).
- ELK ordnet weiterhin bei jeder Änderung neu an, auch beim Wechsel der Darstellung. Das wird mit
  den gespeicherten Positionen in Phase 3 gelöst.
- Die Farbe der Panels und der Toolbar ist nicht einstellbar (nur der Baum und der Hintergrund).

## Abweichungen

- Task 4 (Layout-Richtung) vor Task 3 umgesetzt, weil die App-Einbindung sie braucht.
- Settings-API als eigenes Modul `lib/api/settings.ts`; dafür ist `request` in `client.ts`
  exportiert. Die `Api`-Schnittstelle (und ihr Fake in den Tests) bleibt unverändert.
- Gleichlauf-Test Frontend ↔ Backend liest `schemas.py` per Vite-Import `?raw` (kein `node:fs`,
  dessen Typen im App-tsconfig fehlen).
- Layout-Effekt hängt an `$derived(appearance.style)`: Farbänderungen im Wähler lösen so kein
  neues ELK-Layout aus.
- Nachbesserung nach Kontrollpunkt (Nutzer, 2026-11-11): Bei „Äste“ ist „Karte weiblich“ jetzt
  Herbstgelb (`#f5e3b3`) statt eines zweiten Grüntons. Statt `STYLE_DIRECTION` legt
  `STYLE_LAYOUT` je Darstellung Richtung **und** Ebenenabstand fest (Äste 80 px statt 40), damit
  die Äste schwingen statt als waagerechte Balken zu laufen.
- Task 7, Spike: pywebview öffnet den WinForms-Dialog im aufrufenden Thread; die Server-Threads
  laufen im MTA-Modus → Dialog scheitert still („abgebrochen“). Lösung: Dialog in eigenem
  .NET-Thread im STA-Modus (`window.py`). Vom Nutzer am echten Fenster bestätigt (2026-11-11).
- `POST /api/files/save` lehnt zusätzliche Felder ab (422, `extra="forbid"`) statt sie still zu
  ignorieren. Fehlt der Dialog → 404 mit Code `no_save_dialog`.
- Sicherung im Fenster: Das ZIP entsteht wie bisher zuerst in `data/backups`, dann folgt der Dialog.
  Bei Abbruch bleibt es dort (wie im Browser).
- Erfolgsmeldung „Gespeichert als …“ als eigenes, grünes Hinweis-Banner (verschwindet nach 5 s).
- Für `window.py` gibt es keinen automatischen Test (braucht echtes Fenster); manuell geprüft.

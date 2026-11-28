# AGENTS.md – Hinweise für KI-Werkzeuge

Diese Datei richtet sich an KI-Assistenten (Claude Code, Codex, Copilot, Cursor o. ä.), die
Ahnengrün einrichten, erklären oder weiterentwickeln. Für Menschen ist das [README](README.md)
der Einstieg, die Bedienung steht in [docs/anleitung.md](docs/anleitung.md).

## Was das Projekt ist

Lokale Desktop-App für Familienstammbäume. Ein **FastAPI-Server** (Python, SQLite über
SQLAlchemy + Alembic) läuft nur auf `127.0.0.1`, die **Oberfläche** ist eine Svelte-5-App
(TypeScript, SVG, Layout mit ELK.js), die im Programmfenster (pywebview + Edge WebView2) oder im
Browser läuft. Oberfläche und Server sprechen ausschließlich per HTTP miteinander.

```
backend/      Python-Paket stammbaum (uv-Projekt)
  stammbaum/  api/ (Endpunkte), services/ (Logik), db/ (Modelle, Migrationen anwenden),
              domain/, window.py (Programmfenster), launcher.py (Start per Doppelklick)
  migrations/ Alembic-Migrationen
  tests/      pytest
frontend/     Svelte-App (Vite); src/lib/ Logik mit *.test.ts, src/components/ Oberfläche
seed/         erfundene „Testfamilie“ (JSON + KI-generierte Fotos)
docs/         anleitung.md (Bedienung), design.md (Entscheidungen), plans/ (Umsetzungspläne)
data/         Daten des Nutzers – gitignored, nie anfassen (siehe unten)
```

## Einrichten und starten (Windows)

Voraussetzungen: `uv` und Node.js LTS (README, Abschnitt „Schnellstart“, installiert beides per
`winget`). Python installiert `uv` bei Bedarf selbst.

```powershell
cd frontend; npm ci; npm run build      # Oberfläche bauen → frontend/dist
cd ..\backend; uv sync                  # Python-Umgebung → backend/.venv
uv run stammbaum-fenster                # Programmfenster starten
uv run stammbaum-verknuepfung           # Desktop-Verknüpfung „Ahnengrün“ anlegen
uv run python -m stammbaum              # alternativ: Browserbetrieb auf http://127.0.0.1:8000
```

Im Browserbetrieb steht die Anmelde-Adresse (mit Sitzungsgeheimnis) in `data/sitzung.url` – einmal
öffnen, dann gilt ein Sitzungs-Cookie. Startprotokoll der Verknüpfung: `data/logs/start.log`.

Typische Stolpersteine:
- **`python` nicht direkt aufrufen.** Unter Windows startet `python` oft nur den Microsoft-Store-
  Platzhalter und hängt. Immer `uv run python …` oder `backend/.venv/Scripts/python.exe`.
- Nach `winget install` eine **neue** PowerShell öffnen, sonst fehlen `uv`/`npm` im PATH.
- „Ahnengrün ist bereits geöffnet“: Je Datenordner läuft nur ein Programm (Sperre
  `data/stammbaum.lock`). Fenster und Browser-Server nicht gleichzeitig auf denselben Daten.
- Oberfläche wirkt veraltet: `npm run build` vergessen (die Verknüpfung baut bei Bedarf selbst).

## Tests und Prüfungen

```powershell
cd backend;  uv run pytest              # ~870 Tests, ca. 2 Minuten
cd frontend; npm test                   # vitest
cd frontend; npm run check              # svelte-check + TypeScript
cd backend;  uv run ruff check stammbaum tests; uv run ruff format stammbaum tests
```

- Python wird mit **ruff** formatiert. Im Frontend gibt es **keinen** Formatierer – insbesondere
  **nicht `prettier` laufen lassen** (würde fremde Dateien umformatieren).
- Neue Funktionen testgetrieben: erst ein fehlschlagender Test, dann der Code.
- Dieselben Prüfungen laufen auf GitHub bei jedem Push und Pull-Request
  (`.github/workflows/tests.yml`, Windows). Ein Pull-Request sollte dort grün sein.

## Daten des Nutzers – unbedingt beachten

- `data/` enthält **echte Familiendaten**. Nie dort testen, nichts löschen oder überschreiben.
- Für Tests und Ausprobieren einen eigenen Datenordner nehmen:
  `$env:STAMMBAUM_DATA_DIR = "C:\Temp\ahnengruen-test"` und darin über das Menü am Baumnamen
  „Testfamilie laden …“.
- Nie echte Namen, Daten, Fotos, Sicherungen (`*.zip`) oder GEDCOM-Dateien ins Repository
  übernehmen.

## Konventionen

- **Oberfläche deutsch, Code englisch.** Texte der Oberfläche stehen in
  `frontend/src/lib/labels.de.ts`; Bezeichner, Kommentare im Code dürfen deutsch erklären.
- Datenbankänderungen nur über Alembic: `uv run alembic revision --autogenerate -m "…"` im Ordner
  `backend`, Migration prüfen und **nur die neue Datei** mit ruff formatieren. Das Programm
  migriert beim Öffnen eines Stammbaums selbst und sichert vorher automatisch.
- Fachliche Fehler der API sind `422` mit `{"detail": {"code", "message"}}`.
- Neue oder geänderte Funktionen auch in `docs/anleitung.md` beschreiben; Entscheidungen mit
  Begründung in `docs/design.md`; Fortschritt in `ROADMAP.md`.

## Sicherheit (nicht abschwächen)

- Server nur auf `127.0.0.1`; jede Anfrage braucht das Sitzungs-Cookie (Geheimnis je
  Programmstart), ändernde Anfragen zusätzlich den Header `X-Stammbaum: 1`; strikte
  Host-/Origin-Prüfung. Details: `docs/design.md` und `docs/plans/2026-11-17-plan15-sitzungsgeheimnis.md`.
- Importierte Dateien (GEDCOM, ZIP, Sicherungen) sind fremde Eingaben: Parser ohne
  rückwärtssuchende Regex-Muster und ohne quadratische String-Verkettung; fremde SQLite-Dateien
  werden vor dem Öffnen auf Trigger/Views/fremde Tabellen geprüft.
- Die App ist nicht für den Betrieb im Netz gedacht – keine Änderungen, die sie nach außen öffnen.

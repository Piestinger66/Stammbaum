# Roadmap

Feature-Liste mit Fortschritt. Entscheidungen und Begründungen: [docs/design.md](docs/design.md).
Umsetzungspläne: [Plan 1 – Grundlage + Backend](docs/plans/2026-11-09-plan1-backend.md) ·
Plan 2 – Frontend (als Nächstes).

Legende: `[ ]` offen · `[~]` in Arbeit · `[x]` erledigt

---

## Phase 0 – Grundlage

- [x] Git-Repository angelegt
- [x] Design-Dokument (`docs/design.md`) und Roadmap
- [~] Projektstruktur (`backend/` und `seed/` fertig, `frontend/` folgt in Plan 2)
- [x] MIT-Lizenz (`LICENSE`), README, `.gitignore`
- [x] Python-Setup mit `uv` (FastAPI, SQLAlchemy, Alembic, pytest)
- [ ] Frontend-Setup (Vite + Svelte + TypeScript, Vitest)
- [x] Testdaten `seed/testfamilie.json` (20 fiktive Personen, 4 Generationen, inkl. Sonderfälle)
- [x] Seed-Skript: Testdaten in frische Datenbank laden

## Phase 1 – MVP: Erfassen + funktionale Ansicht

- [x] Datentyp „unscharfes Datum“ (Qualifier, Teildaten, Sortierschlüssel) inkl. Tests
- [x] Datenmodell Person + Familie + Kind-Beziehung, Alembic-Migration
- [x] API: Personen anlegen/lesen/ändern/löschen
- [x] API: Familien anlegen/lesen/ändern/löschen, Kinder zuordnen
- [x] Validierung: harte Fehler (Zyklen, Duplikate) und Warnungen (Unplausibles)
- [x] `GET /api/tree` – Gesamtdaten für die Ansicht
- [ ] **Layout-Spike:** `family-chart` vs. ELK.js vs. eigenes Generationen-Layout
- [ ] Klassische Baumansicht (SVG) mit Zoom und Pan
- [ ] Klick auf Person öffnet Bearbeitung
- [ ] Personenformular mit Schnellaktionen (Kind / Partner / Eltern hinzufügen)
- [x] GEDCOM-5.5.1-Export (API; Button folgt mit dem Frontend)
- [x] Datensicherung (API über SQLite-Backup; Button folgt mit dem Frontend)

## Phase 2 – Darstellung und Komfort

- [ ] Foto je Person hochladen und anzeigen
- [ ] Zweige ein- und ausblenden
- [ ] Suche nach Personen
- [ ] Farben editierbar (Rahmen der Personen-Kästchen, Verbindungslinien, …)
- [ ] Weitere Darstellungen („verspielt“, „Baum mit Ästen“, …)
- [ ] pywebview-Fenster zum Ausprobieren (Option D)

## Phase 3 – Gestaltung

- [ ] Ansichten mit gespeicherten Positionen (getrennt von Personendaten)
- [ ] Freies Verschieben von Einträgen und Gruppen
- [ ] Editierfunktionen für ganze Gruppen
- [ ] Freie Platzierung von Texten
- [ ] Hintergrundbild (Upload; Auto-Fit, damit alle Kästchen auf dem Bild liegen)
- [ ] Bild der aktuellen Ansicht erzeugen (PNG / SVG / PDF)

## Phase 4 – Verteilung

- [ ] GEDCOM-Import (5.5.1, später 7.0)
- [ ] Datenschutz-Filter beim Export (lebende Personen ausblenden/anonymisieren)
- [ ] Natives Programmfenster (pywebview) als Standardstart
- [ ] Installer (PyInstaller) für Nutzer ohne Entwicklungsumgebung
- [ ] README „Bekannte Grenzen“ (keine Auth → nicht öffentlich hosten)
- [ ] Veröffentlichung auf GitHub

## Phase 5 – Ausbau

- [ ] Quellenverwaltung (Herkunft jeder Angabe)
- [ ] Orte als eigene Einträge (Koordinaten, Kirchengemeinde)
- [ ] Rechercheaufgaben je Person
- [ ] GEDCOM-7.0-Export
- [ ] KI-generierte Hintergrundbilder

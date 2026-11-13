# Roadmap

Feature-Liste mit Fortschritt. Entscheidungen und Begründungen: [docs/design.md](docs/design.md).
Umsetzungspläne: [Plan 1 – Grundlage + Backend](docs/plans/2026-11-09-plan1-backend.md) ·
[Plan 2 – Frontend](docs/plans/2026-11-09-plan2-frontend.md) ·
[Plan 3 – Foto, Ein-/Ausblenden, Suche](docs/plans/2026-11-10-plan3-komfort.md) ·
[Plan 4 – Farben, Baum mit Ästen, Programmfenster](docs/plans/2026-11-11-plan4-darstellung.md) ·
[Plan 5 – Ansichten und freies Verschieben](docs/plans/2026-11-11-plan5-ansichten.md) ·
[Plan 6 – Gestaltung in kleinen Schritten](docs/plans/2026-11-11-plan6-gestaltung.md).

Legende: `[ ]` offen · `[~]` in Arbeit · `[x]` erledigt

---

## Phase 0 – Grundlage

- [x] Git-Repository angelegt
- [x] Design-Dokument (`docs/design.md`) und Roadmap
- [x] Projektstruktur (`backend/`, `frontend/`, `seed/`)
- [x] MIT-Lizenz (`LICENSE`), README, `.gitignore`
- [x] Python-Setup mit `uv` (FastAPI, SQLAlchemy, Alembic, pytest)
- [x] Frontend-Setup (Vite + Svelte + TypeScript, Vitest)
- [x] Testdaten `seed/testfamilie.json` (20 fiktive Personen, 4 Generationen, inkl. Sonderfälle)
- [x] Seed-Skript: Testdaten in frische Datenbank laden

## Phase 1 – MVP: Erfassen + funktionale Ansicht

- [x] Datentyp „unscharfes Datum“ (Qualifier, Teildaten, Sortierschlüssel) inkl. Tests
- [x] Datenmodell Person + Familie + Kind-Beziehung, Alembic-Migration
- [x] API: Personen anlegen/lesen/ändern/löschen
- [x] API: Familien anlegen/lesen/ändern/löschen, Kinder zuordnen
- [x] Validierung: harte Fehler (Zyklen, Duplikate) und Warnungen (Unplausibles)
- [x] `GET /api/tree` – Gesamtdaten für die Ansicht
- [x] **Layout-Spike:** Entscheidung für ELK.js (Begründung in docs/design.md)
- [x] Klassische Baumansicht (SVG) mit Zoom und Pan
- [x] Klick auf Person öffnet Bearbeitung
- [x] Personenformular mit Schnellaktionen (Kind / Partner / Eltern hinzufügen)
- [x] GEDCOM-5.5.1-Export
- [x] Datensicherung per Knopfdruck (SQLite-Backup)
- [x] Familienformular (Art der Verbindung, Heirat, Ende, Kinder) per Klick auf den Knotenpunkt
- [x] Backend liefert das gebaute Frontend aus (`http://127.0.0.1:8000`)
- [x] **Bestehende Personen verbinden** (als Partner, Elternteil oder Kind). Umgesetzt mit Plan 7: „Bestehende wählen …“ in den Schnellaktionen ([docs/plans/2026-11-12-plan7-verbinden.md](docs/plans/2026-11-12-plan7-verbinden.md))
- [x] Automatische Sicherung auch beim Löschen einer einzelnen Person (nutzt denselben Weg wie das Löschen markierter Personen)
- [x] Sicherung wiederherstellen per Knopf (Liste aus data/backups oder andere Datei, Löschen alter Sicherungen; Plan 8)

## Phase 2 – Darstellung und Komfort

- [x] Foto je Person hochladen und anzeigen (Sicherung jetzt als ZIP mit Fotos)
- [x] Zweige ein- und ausblenden
- [x] Suche nach Personen
- [x] Farben editierbar (8 Farbfelder je Darstellung, im Backend gespeichert)
- [x] Weitere Darstellung „Baum mit Ästen“ (Älteste unten, Astlinien, Blattkarten)
- [ ] Darstellung „verspielt“ (zurückgestellt, bis Klassisch und Äste im Gebrauch sind)
- [x] pywebview-Fenster zum Ausprobieren (Option D) inkl. nativem Speichern-Dialog

## Phase 3 – Gestaltung

- [x] Ansichten mit gespeicherten Positionen (getrennt von Personendaten) – behebt auch, dass ELK bei Änderungen neu anordnet
- [x] Freies Verschieben einzelner Einträge (Raster, Rückgängig)
- [x] **Nächste Generation der ausgewählten Person hervorheben** (Wunsch 2026-11-11, Entscheidungen
      stehen fest): *Fokus-Modus* – ausgewählte Person, Partner, **Eltern und Kinder** bleiben
      kräftig, ihre Linien dick in der Markierungsfarbe (Eltern/Kinder in zwei Abstufungen), alles
      andere blass (~35 %). Klick ins Leere hebt den Fokus auf. In Klassisch und Äste.
      Später denkbar: ganzer Zweig (alle Vorfahren/Nachkommen), z. B. mit Umschalttaste
- [x] Freies Verschieben von Gruppen (Strg+Klick, Rahmen mit Umschalt)
- [x] Editierfunktionen für ganze Gruppen (ausrichten/verteilen, Kartenfarbe, löschen)
- [x] Freie Platzierung von Texten (je Ansicht; Größe, Ausrichtung, Fett/Kursiv, Farbe, Rahmen)
- [x] Hintergrundbild (Upload; Auto-Fit, damit alle Kästchen auf dem Bild liegen)
- [x] Bild der aktuellen Ansicht erzeugen (PNG / SVG / PDF)

## Phase 4 – Verteilung

- [ ] GEDCOM-Import (5.5.1, später 7.0)
- [x] Datenschutz-Filter beim GEDCOM-Export (Lebende anonymisiert, Häkchen „verstorben“; Plan 9) – Bildexport bewusst ohne Filter
- [ ] Natives Programmfenster (pywebview) als Standardstart
- [x] Bequemer Start per Doppelklick (Desktop-Verknüpfung ohne Konsole, baut das Frontend nur bei Bedarf; `uv run stammbaum-verknuepfung`)
- [x] Schutz gegen doppelten Start (Sperre je Datenordner; Fenster und Server schließen sich aus)
- [ ] Hinweis „bereits geöffnet“ erscheint hinter anderen Fenstern, trotz MB_TOPMOST/MB_SETFOREGROUND. Ideen: Fenster der laufenden Instanz nach vorne holen statt Hinweis, oder AttachThreadInput/AllowSetForegroundWindow
- [x] Benutzeranleitung für neue Anwender ([docs/anleitung.md](docs/anleitung.md)): was jeder Knopf und jede Aktion bewirkt. Wächst laufend mit Verständnisfragen; zur Verteilung vollständig
- [ ] Installer (PyInstaller) für Nutzer ohne Entwicklungsumgebung
- [x] README „Bekannte Grenzen“ (keine Auth → nicht öffentlich hosten)
- [ ] Veröffentlichung auf GitHub

## Phase 5 – Ausbau

- [ ] Quellenverwaltung (Herkunft jeder Angabe)
- [ ] Orte als eigene Einträge (Koordinaten, Kirchengemeinde)
- [ ] Rechercheaufgaben je Person
- [ ] GEDCOM-7.0-Export
- [ ] KI-generierte Hintergrundbilder

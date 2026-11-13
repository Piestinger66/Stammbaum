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

## Wunschliste 2026-11-13 (bewertet, in dieser Reihenfolge)

Alle fünf Wünsche sind machbar, keiner ist unmöglich. Die Reihenfolge folgt den Abhängigkeiten:
erst kleine Gewinne, dann „mehrere Stammbäume“ als Grundlage für das Testdaten-Set, die
Seitenleiste zuletzt, weil 3 und 4 neue Menüpunkte bringen und das Menü dann nur einmal neu
geordnet werden muss. Jeder Punkt bekommt vor der Umsetzung einen kurzen Entwurf mit dir.

1. [x] **Hintergrundbild ausblenden** – Häkchen „Hintergrundbild anzeigen“ im Panel
       „Darstellung“; vorübergehend für alle Ansichten bis zum Neuladen, nichts gespeichert
       (Nutzerentscheidung). Bildexport folgt dem, was zu sehen ist.
2. [x] **Eigenes Programm-Icon** – vorhandenes Baum-Symbol (Nutzerentscheidung) jetzt auch für
       Fenster, Taskleiste (eigene App-ID) und Browser-Tab (`/favicon.ico`); Task-Manager zeigt
       weiterhin „Python“ bis zum Installer. Ursprüngliche Bewertung: Es gibt schon
       `assets/stammbaum.ico` für die Desktop-Verknüpfung, aber das Fenster und die Taskleiste zeigen
       das Python-Symbol (das Fenster läuft unter `pythonw.exe`), und der Browser-Tab hat kein
       Symbol. Machbar: Favicon für den Browser, Fenster-/Taskleistensymbol per Windows-Aufruf
       (eigene App-ID + Symbol am Fenster setzen). Vollständig sauber (auch im Task-Manager) erst
       mit dem Installer, der das Symbol in die `.exe` einbettet. Offen: Motiv – vorhandenes Symbol
       übernehmen oder neu gestalten.
3. [ ] **Mehrere Stammbäume** – Entwurf mit Nutzer abgestimmt, Umsetzung nach
       `docs/plans/2026-11-13-plan10-mehrere-baeume.md`. *Mittel bis groß, sinnvoll.* Getrennte Bäume (z. B. „Meine
       Familie“, „Testfamilie“) mit Wechsel per Menü, „Neuer Stammbaum“, umbenennen, löschen.
       Empfohlener Weg: je Baum ein eigener Datenordner (Datenbank, Fotos, Sicherungen) – Sicherung,
       Wiederherstellen, Migration und Doppelstart-Schutz arbeiten schon je Ordner und lassen sich
       wiederverwenden; Wechsel im laufenden Betrieb wie beim Wiederherstellen. Die heutigen Daten
       werden beim ersten Start der erste Baum. Risiken: Pfade in Launcher und Fenster, welcher
       Baum beim Start geöffnet wird.
4. [ ] **Testdaten-Set „Testfamilie“** – *mittel, sinnvoll; setzt 3 voraus.* Ausbau von
       `seed/testfamilie.json` (heute 20 Personen, 1890–1985, eine Adoption, eine Scheidung) zu einem
       Set, das jede Beziehungsart abdeckt: Halbgeschwister aus zweiter Ehe, Scheidung und
       Wiederheirat, Pflege- und Adoptivkind, Zwillinge, unbekannter Elternteil, Alleinerziehende,
       gleichgeschlechtliches Paar, „divers“, Ahnenschwund (Ehe unter Cousins), verstorben ohne
       Datum, alle Arten unscharfer Daten, Lebende für den Datenschutz-Filter – über 4 volle
       Generationen. Laden per Menü als eigener Baum „Testfamilie“ (ersetzt nur diesen Baum, nie
       deine echten Daten). Offen: die drei KI-Porträts liegen nur lokal in `data/testfotos`
       (gitignored) – ins (private) Repo aufnehmen, damit das Set vollständig ist? Hinweis: Die
       Frontend-Tests nutzen dieselbe Datei und müssen mitwachsen.
5. [ ] **Seitenleiste links statt Werkzeugleiste oben** – *mittel, sinnvoll.* Die Leiste oben hat
       inzwischen 12 Bedienelemente und wird eng. Neu: Leiste links, nach Themen gruppiert (Baum,
       Ansicht, Gestaltung, Export/Sicherung), wegklappbar auf eine schmale Symbolleiste; der
       Zustand bleibt gemerkt. Die Panels (Formular, Darstellung, …) bleiben rechts. Reine
       Oberfläche, kein Backend. Offen: Symbole nur im eingeklappten Zustand oder immer.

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

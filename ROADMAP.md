# Roadmap

Feature-Liste mit Fortschritt. Entscheidungen und Begründungen: [docs/design.md](docs/design.md).
Umsetzungspläne: [Plan 1 – Grundlage + Backend](docs/plans/2026-11-09-plan1-backend.md) ·
[Plan 2 – Frontend](docs/plans/2026-11-09-plan2-frontend.md) ·
[Plan 3 – Foto, Ein-/Ausblenden, Suche](docs/plans/2026-11-10-plan3-komfort.md) ·
[Plan 4 – Farben, Baum mit Ästen, Programmfenster](docs/plans/2026-11-11-plan4-darstellung.md) ·
[Plan 5 – Ansichten und freies Verschieben](docs/plans/2026-11-11-plan5-ansichten.md) ·
[Plan 6 – Gestaltung in kleinen Schritten](docs/plans/2026-11-11-plan6-gestaltung.md) ·
[Plan 17 – Karte mit dynamischer Höhe](docs/plans/2026-11-21-plan17-dynamische-karten.md) ·
[Plan 18 – Quellenverwaltung](docs/plans/2026-11-21-plan18-quellen.md) ·
[Plan 19 – Orte](docs/plans/2026-11-22-plan19-orte.md) ·
[Plan 20 – Recherche](docs/plans/2026-11-22-plan20-recherche.md) ·
[Plan 21 – Veröffentlichung](docs/plans/2026-11-28-plan21-veroeffentlichung.md) ·
[Plan 22 – Berichte als PDF](docs/plans/2026-12-07-plan22-berichte.md).

**Version 1 (Nutzerwahl 2026-11-21):** zuerst Phase 5 (Quellen → Orte → Rechercheaufgaben),
danach Phase 4 (Installer, Programmfenster als Standardstart, Veröffentlichung). Alles Weitere
kommt in eine Folgeversion. Phase 5 ist abgeschlossen (2026-11-25); KI-Hintergrundbilder sind
gestrichen (Nutzerwahl 2026-11-25). Der Installer ist auf unbestimmte Zeit verschoben; Version 1.0
erscheint als Quellcode auf GitHub (Nutzerwahl 2026-11-28, Plan 21).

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
3. [x] **Mehrere Stammbäume** – umgesetzt nach `docs/plans/2026-11-13-plan10-mehrere-baeume.md`:
       je Baum ein eigener Ordner `data/baeume/<name-kennung>/`, Menü am Baumnamen oben links
       (wechseln, neu, aus Sicherung anlegen, umbenennen, löschen mit Sicherung + Papierkorb),
       Start mit dem zuletzt geöffneten Baum, Baumname in Titelleiste und Browser-Tab, einmaliger
       Umzug der alten Ablage. Fenstertitel im echten Programmfenster bestätigt (2026-11-13).
4. [x] **Testdaten-Set „Testfamilie“** – umgesetzt nach
       `docs/plans/2026-11-13-plan11-testfamilie.md`: 31 Personen in fünf Generationen mit allen
       Beziehungsarten (Scheidung/Wiederheirat, Halbgeschwister, Adoptiv- und Pflegekind,
       Zwillinge, Alleinerziehende, gleichgeschlechtliches Paar, divers/unbekannt, Ahnenschwund,
       verstorben ohne Datum, alle unscharfen Daten, Lebende), Fotos mit Bildausschnitt
       (`seed/fotos`). Menüpunkt „Testfamilie laden …“ ersetzt nur den Baum „Testfamilie“ (mit
       Sicherung). Befund dabei: Layout bei Ahnenschwund → Punkt 8.
5. [x] **Seitenleiste links statt Werkzeugleiste oben** (2026-11-14) – oben Baumname und Suche,
       darunter vier Bereiche Bearbeiten · Ansicht · Export und Sicherung (Nutzerwahl „4 Gruppen“),
       Symbole immer neben dem Text (Nutzerwahl), wegklappbar auf eine schmale Symbolleiste; der
       Zustand bleibt im Browser gemerkt, Strg+F klappt eingeklappt auf. Die Panels bleiben rechts.
       Reine Oberfläche (`Sidebar.svelte`, `lib/icons.ts`, `lib/sidebar.ts`), kein Backend.
6. [x] **Ordnername folgt dem Baumnamen** (Nachtrag 2026-11-13, umgesetzt 2026-11-14 als
       „sofort, sonst vormerken“: der geöffnete Baum wird kurz geschlossen, umbenannt und wieder
       geöffnet; nur wenn Windows sperrt, zieht der Ordner beim nächsten Öffnen nach – siehe
       design.md). Ursprüngliche Bewertung: *klein bis mittel, machbar.*
       Heute ändert Umbenennen nur `baum.json` (Plan-10-Entscheidung: robust gegen gesperrte
       Dateien). Ein geöffneter Baum lässt sich unter Windows nicht umbenennen, weil die Datenbank
       offen ist. Lösung: Ordner sofort umbenennen, wenn der Baum nicht geöffnet ist; beim geöffneten
       Baum den neuen Ordnernamen vormerken und vor dem nächsten Öffnen (Start oder Wechsel)
       nachziehen. Mit dem Ordnernamen ändert sich die Baum-ID – `programm.json` muss mitziehen.
       Kennung am Ende (`-3f9a`) bleibt, damit gleiche Namen nach Löschen/Neuanlegen nie kollidieren.
7. [x] **Dateiauswahl startet im Datenordner** (Nachtrag 2026-11-13, umgesetzt 2026-11-14 wie
       vorgeschlagen; `POST /api/files/pick-zip`, siehe design.md; am echten
       Programmfenster vom Nutzer bestätigt). Ursprüngliche Bewertung: *klein, nur im
       Programmfenster.* Bei „Aus Sicherung anlegen“ und „Wiederherstellen → Andere Datei wählen“
       soll der Dateidialog gleich im Datenordner starten. Im **Programmfenster** geht das über den
       nativen Öffnen-Dialog von pywebview (wie beim Speichern schon umgesetzt). Im **Browser** ist es
       nicht möglich: Browser erlauben einer Webseite aus Sicherheitsgründen nicht, den Startordner
       der Dateiauswahl vorzugeben. Vorschlag Startordner: „Aus Sicherung anlegen“ →
       `data/geloeschte-baeume` (dort liegen die Sicherungen gelöschter Bäume), sonst `data/baeume`;
       „Andere Datei wählen“ beim Wiederherstellen → `backups` des geöffneten Baums.
8. [x] **Layout bei Ahnenschwund** (Befund aus Plan 11, 2026-11-13; umgesetzt 2026-11-14: Paare
       als Block an ELK + `LINEAR_SEGMENTS`/`thoroughness 50`, Nutzerwahl nach Messung – alle Paare
       nebeneinander, 22 % schmaler, siehe design.md). Ursprüngliche Bewertung: *mittel, eigener Entwurf.*
       Die Testfamilie enthält eine Cousin-Ehe (Florian–Julia). Das automatische Layout (ELK) reißt
       dadurch zwei Paare auseinander: Karl–Hedwig (1077 px) und Florian–Julia (560 px, eine Karte
       dazwischen). Gemessen ohne Erfolg: `thoroughness 50`, Greedy-Switch zweiseitig, Modell-
       reihenfolge (nur verschoben), interaktive Kreuzungsminimierung (8 Paare getrennt). Paare
       stehen bisher nur „von selbst“ nebeneinander – Idee: ein Paar als **einen** Block an ELK geben.
       (Früherer Notbehelf: Karten von Hand ziehen. Der Test `elkLayout.test.ts` prüft jetzt, dass
       jedes Paar direkt nebeneinander steht – in beiden Darstellungen.)
9. [x] **Ehe am Knotenpunkt erkennbar** (Nachtrag 2026-11-14) – verschlungene goldene Ringe für
       eine bestehende Ehe, getrennte graue Ringe für eine beendete (Ende eingetragen), Kreis für
       Partnerschaft/unbekannt (`lib/tree/marriage.ts`). Nicht zwischen den Karten, weil Partner
       nicht sicher nebeneinander stehen (siehe Punkt 8).

## Wunschliste 2026-11-19

1. [x] **Personenkarte: Geburt und Tod je eigene Zeile mit Ort** – Plan 17 (2026-11-21).
2. [x] **Lange Namen umbrechen statt kürzen** – höchstens 2 Zeilen, Karte mit dynamischer Höhe,
       Foto oben, „Neu anordnen“ nach der höchsten Karte – Plan 17.
3. [x] **App heißt „Ahnengrün“** – nur sichtbare Texte; interne Namen bleiben (2026-11-19).
4. [x] **Hochzeitsdatum am Knotenpunkt** – klein über den Ringen, bei wenig Platz nur das Jahr,
       Tooltip mit Datum und Ort (2026-11-19, Position über den Ringen seit 2026-11-21).

## Phase 4 – Verteilung

- [x] GEDCOM-Import (5.5/5.5.1) als neuer Stammbaum mit Importbericht – Plan 12 (2026-11-14); getestet mit Torture Test und Queen.ged (siehe docs/design.md, Abschnitt 8). Offen: Zusammenführen mit bestehendem Baum
- [x] GEDCOM-7.0-Import (Plan 13, 2026-11-14) – getestet mit allen 23 offiziellen Testdateien von FamilySearch (nur lokal; siehe docs/design.md, Abschnitt 8)
- [x] Fotos beim GEDCOM-Import + GEDZIP-Import (`.gdz`) – Plan 14 (2026-11-15): Fotos aus ZIP/GEDZIP oder (im Programmfenster) aus dem Ordner neben der `.ged`; ein Hauptbild je Person (`_PRIM`, sonst erstes Bild), übrige Dateien in den Anmerkungen; getestet mit den offiziellen GEDZIP-Dateien und am echten Fenster-Dialog
- [x] Datenschutz-Filter beim GEDCOM-Export (Lebende anonymisiert, Häkchen „verstorben“; Plan 9) – Bildexport bewusst ohne Filter
- [x] Natives Programmfenster (pywebview) als Standardstart (2026-11-28: pywebview feste Abhängigkeit, `uv run stammbaum-fenster`; Verknüpfung ohne `--extra fenster`)
- [x] Bequemer Start per Doppelklick (Desktop-Verknüpfung ohne Konsole, baut das Frontend nur bei Bedarf; `uv run stammbaum-verknuepfung`)
- [x] Schutz gegen doppelten Start (Sperre je Datenordner; Fenster und Server schließen sich aus)
- [x] Hinweis „bereits geöffnet“ erschien hinter anderen Fenstern → zweiter Start holt jetzt das Fenster der laufenden Instanz nach vorne (Prozessnummer in `data/stammbaum.pid`, 2026-11-28); Hinweis nur noch als Notlösung
- [x] `index.html` mit `Cache-Control: no-cache`, damit nach Updates die neue Oberfläche lädt (2026-11-28)
- [x] Benutzeranleitung für neue Anwender ([docs/anleitung.md](docs/anleitung.md)): was jeder Knopf und jede Aktion bewirkt. Wächst laufend mit Verständnisfragen; zur Verteilung vollständig
- [ ] Installer (PyInstaller) für Nutzer ohne Entwicklungsumgebung – **verschoben** (2026-11-28); Vorüberlegungen: Inno-Setup-Setup.exe ohne Adminrechte, Daten in `%LOCALAPPDATA%\Ahnengrün`
- [x] README „Bekannte Grenzen“ (keine Auth → nicht öffentlich hosten)
- [x] Sicherheitsprüfung 2026-11-15 (Claude Security, 7 LOW-Befunde) abgearbeitet (2026-11-17): ReDoS/quadratische Laufzeit beim GEDCOM-Import (F3–F5), fremde Sicherungen vor der Migration prüfen (F6), Pflicht-Header gegen fremde localhost-Seiten (F2), Sitzungsgeheimnis gegen andere lokale Prozesse/Konten (F1/F7, Plan 15)
- [x] Automatische Tests auf GitHub (Actions, Windows) und Dependabot-Hinweise (2026-11-28)
- [x] Veröffentlichung von Version 1.0 auf GitHub (Quellcode, README für Fremde, AGENTS.md, Sicherheitsprüfung ohne Befund) – Plan 21, Release [v1.0.0](https://github.com/Piestinger66/Stammbaum/releases/tag/v1.0.0) am 2026-11-28

## Phase 5 – Ausbau (abgeschlossen 2026-11-25)

- [x] Quellenverwaltung (Herkunft jeder Angabe) – Plan 18 (2026-11-21): Quelle + Beleg mit
      Fundstelle je Angabe, Scans, Übersicht „Quellen“, GEDCOM in beide Richtungen
- [x] Orte als eigene Einträge – Plan 19 (2026-11-22): Ortsverzeichnis mit Kirchengemeinde,
      Koordinaten und Kartenlink, Vorschläge im Formular, Zusammenführen, GEDCOM in beide
      Richtungen; Sicherung vor Datenbank-Updates
- [x] Rechercheaufgaben – Plan 20 (2026-11-25): je Person oder allgemein, mit Priorität,
      „wo suchen“ und Erledigt-Datum; Abschnitt im Personenformular, Übersicht „Recherche“,
      Kartenzeichen „🔍 n“ (abschaltbar), GEDCOM in beide Richtungen
- [x] GEDCOM-7.0-Export (Wahl neben 5.5.1, „divers“ als SEX X) und Export mit Fotos als ZIP (5.5.1) oder GEDZIP (7.0) – Plan 16 (2026-11-18); Fotos anonymisierter Lebender bleiben draußen; Rundreise für beide Versionen getestet, Fenster-Dialog vom Nutzer geprüft
- ~~KI-generierte Hintergrundbilder~~ – gestrichen (Nutzerwahl 2026-11-25); eigene
      Hintergrundbilder lassen sich weiterhin hochladen

## Phase 6 – Nach Version 1.0

- [~] Berichte als PDF: Personenblatt, Ahnenliste (Kekule), Nachkommenliste (d'Aboville) mit
      Fotos, Quellenangaben, Anmerkungen und Häkchen „Lebende anonymisieren“ – Plan 22
      (Entwurf abgestimmt 2026-12-07)

# Ahnengrün

Lokale App zum Erfassen, Verwalten und Darstellen eines Familienstammbaums.
Läuft komplett auf dem eigenen Rechner (Server + Datenbank), Bedienung im Browser.

- Entscheidungen und Architektur: [docs/design.md](docs/design.md)
- **Bedienung: [docs/anleitung.md](docs/anleitung.md)** (was die Knöpfe und Aktionen bewirken)
- Funktionsumfang und Fortschritt: [ROADMAP.md](ROADMAP.md)

## Entwicklung

Voraussetzungen: [uv](https://docs.astral.sh/uv/) und Node.js (LTS) mit npm

    # Backend
    cd backend
    uv sync                              # Abhängigkeiten installieren
    uv run pytest                        # Tests
    uv run python -m stammbaum.seed      # Testdaten in den zuletzt geöffneten (leeren) Baum laden
    uv run stammbaum-fenster             # Programm starten (Programmfenster, Standard)
    uv run python -m stammbaum           # alternativ Browserbetrieb → http://127.0.0.1:8000
    uv run stammbaum-verknuepfung        # Desktop-Verknüpfung „Ahnengrün“ anlegen (Windows)

Die Verknüpfung startet das Programmfenster ohne Konsole (`uvw run … stammbaum-start`) und
baut das Frontend vorher nur, wenn sich Quellen oder Abhängigkeiten geändert haben.
Bequemer als `seed`: im Programm „Testfamilie laden …“ im Menü am Baumnamen (eigener Baum
„Testfamilie“, Daten aus `seed/testfamilie.json` mit Fotos aus `seed/fotos`).
Protokoll des letzten Starts: `data/logs/start.log`.

Optional für den GEDCOM-Import: öffentliche Prüfdateien ablegen – dann prüft
`tests/test_gedcom_samples.py` sie mit, sonst wird der Test übersprungen:

- `testdata/gedcom/`: Torture Test und `Queen.ged` aus
  [findmypast/gedcom-samples](https://github.com/findmypast/gedcom-samples) (GEDCOM 5.5)
- `testdata/gedcom70/`: alle `.ged` und die beiden `.gdz` (GEDZIP mit Fotos) aus
  [FamilySearch/GEDCOM.io, testfiles/gedcom70](https://github.com/FamilySearch/GEDCOM.io/tree/main/testfiles/gedcom70)
  (offizielle Testdateien zu GEDCOM 7.0)

`testdata/` ist gitignored (beide Sammlungen nennen keine Lizenz). Liste und Ergebnisse:
[design.md, Abschnitt 8](docs/design.md#gedcom-import-getestet-mit).

Je Datenordner läuft höchstens ein Programm (Fenster oder Server): eine Betriebssystem-Sperre
auf `data/stammbaum.lock` verhindert den Doppelstart und wird auch nach einem Absturz frei.
Für die Entwicklung heißt das: Server (`python -m stammbaum`) und Programmfenster nicht
gleichzeitig auf denselben Daten starten.

**Anmelden im Browser:** Die API verlangt ein Sitzungs-Cookie (neues Geheimnis bei jedem Start,
[Plan 15](docs/plans/2026-11-17-plan15-sitzungsgeheimnis.md)). Das Programmfenster meldet sich
selbst an. Beim Browser-Betrieb schreibt `python -m stammbaum` die Anmelde-Adresse nach
`<Datenordner>/sitzung.url` (Standard `data/sitzung.url`) – einmal im Browser öffnen, danach
gelten Oberfläche, `/docs` und Fotos. Für den Vite-Server dieselbe Adresse mit
`http://localhost:5173` statt `http://127.0.0.1:8000`. Ändernde Anfragen brauchen zusätzlich den
Header `X-Stammbaum: 1` (setzt das Frontend selbst; für `curl` von Hand angeben).

**GEDCOM-Export über die API** ([Plan 16](docs/plans/2026-11-18-plan16-gedcom7-export.md)):
`GET /api/export/gedcom?version=5.5.1|7.0&photos=true|false&anonymize_living=true|false`. Ohne
Angaben: 5.5.1, ohne Fotos, Lebende anonymisiert. Mit `photos=true` kommt ein Archiv (`.zip` bzw.
`.gdz`); die Zahl der Fotos steht im Antwort-Header `X-Stammbaum-Fotos`.

    # Frontend (zweites Terminal)
    cd frontend
    npm install
    npm test                             # Tests
    npm run dev                          # Entwicklungsserver → http://localhost:5173
    npm run build                        # danach liefert der Backend-Server die App selbst aus

Die API-Dokumentation zum Ausprobieren liegt unter `http://127.0.0.1:8000/docs`.

## Daten und Sicherung

Alle Daten liegen im Ordner `data/` (änderbar über die Umgebungsvariable `STAMMBAUM_DATA_DIR`).
Jeder Stammbaum ist ein eigener Ordner `data/baeume/<name-kennung>/` (folgt beim Umbenennen dem
Namen, die Kennung bleibt) mit `baum.json` (Name),
`stammbaum.db` (Datenbank inkl. Darstellungs-Einstellungen), `photos/` und `backups/`. Über das
Menü am Baumnamen oben in der Seitenleiste wechselst du zwischen Stammbäumen, legst neue an (leer, aus einer
Sicherung oder aus einer GEDCOM-Datei eines anderen Ahnenprogramms – auch als ZIP/GEDZIP mit Fotos), benennst um oder löschst (vorher Sicherung nach `data/geloeschte-baeume/`, dann
Papierkorb). Beim Start öffnet sich der zuletzt geöffnete Stammbaum (`data/programm.json`). Eine
ältere Ablage direkt in `data/` zieht beim ersten Start einmalig in „Mein Stammbaum“ um.

„Sicherung erstellen“ legt ein ZIP des geöffneten Stammbaums in dessen `backups/` ab und bietet es
zum Herunterladen an (im Programmfenster: „Speichern unter“-Dialog). Vor jedem Löschen von
Personen und vor jedem Wiederherstellen sichert die App automatisch (Anlass im Dateinamen).
„Wiederherstellen …“ holt eine Sicherung oder eine andere ZIP-Datei im laufenden Betrieb zurück –
geprüft, ganz oder gar nicht, mit Sicherheitskopie des vorherigen Stands. Details:
[Mehrere Stammbäume](docs/anleitung.md#mehrere-stammbäume) und
[Sicherung, Wiederherstellen, Notweg von Hand](docs/anleitung.md#sicherung-und-wiederherstellung).

## Bekannte Grenzen

Die App hat **keine Benutzeranmeldung** und lauscht nur auf `127.0.0.1`. Ein Geheimnis je
Programmstart schützt die Daten vor anderen Programmen und Windows-Konten auf demselben PC, ersetzt
aber keine Benutzerverwaltung. Sie darf in dieser Form nicht auf einem öffentlich erreichbaren
Server betrieben werden.

## Lizenz

MIT – siehe [LICENSE](LICENSE).

### Verwendete Bibliotheken mit abweichender Lizenz

- [ELK.js](https://github.com/kieler/elkjs) (Baum-Layout) – Eclipse Public License 2.0.
  Wird unverändert als Bibliothek eingebunden; Quelltext und Lizenz siehe Projektseite.

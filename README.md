# Stammbaum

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
    uv run python -m stammbaum.seed      # Testdaten laden
    uv run python -m stammbaum           # Server starten → http://127.0.0.1:8000
    uv run --extra fenster stammbaum-fenster   # alternativ als Programmfenster (pywebview)
    uv run stammbaum-verknuepfung        # Desktop-Verknüpfung „Stammbaum“ anlegen (Windows)

Die Verknüpfung startet das Programmfenster ohne Konsole (`uvw run … stammbaum-start`) und
baut das Frontend vorher nur, wenn sich Quellen oder Abhängigkeiten geändert haben.
Protokoll des letzten Starts: `data/logs/start.log`.

Je Datenordner läuft höchstens ein Programm (Fenster oder Server): eine Betriebssystem-Sperre
auf `data/stammbaum.lock` verhindert den Doppelstart und wird auch nach einem Absturz frei.
Für die Entwicklung heißt das: Server (`python -m stammbaum`) und Programmfenster nicht
gleichzeitig auf denselben Daten starten.

    # Frontend (zweites Terminal)
    cd frontend
    npm install
    npm test                             # Tests
    npm run dev                          # Entwicklungsserver → http://localhost:5173
    npm run build                        # danach liefert der Backend-Server die App selbst aus

Die API-Dokumentation zum Ausprobieren liegt unter `http://127.0.0.1:8000/docs`.

## Daten und Sicherung

Alle Daten liegen im Ordner `data/` (änderbar über die Umgebungsvariable `STAMMBAUM_DATA_DIR`):
`stammbaum.db` (Datenbank inkl. Darstellungs-Einstellungen) und `photos/` (Fotos).
„Sicherung erstellen“ legt ein ZIP mit beidem in `data/backups/` ab und bietet es zum
Herunterladen an (im Programmfenster: „Speichern unter“-Dialog). Vor jedem Löschen von Personen
und vor jedem Wiederherstellen sichert die App automatisch (Anlass im Dateinamen).
„Wiederherstellen …“ holt eine Sicherung aus `data/backups` oder eine andere ZIP-Datei im
laufenden Betrieb zurück – geprüft, ganz oder gar nicht, mit Sicherheitskopie des vorherigen
Stands. Details und der Notweg von Hand: [docs/anleitung.md](docs/anleitung.md#sicherung-und-wiederherstellung).

## Bekannte Grenzen

Die App hat **keine Anmeldung** und lauscht nur auf `127.0.0.1`. Sie darf in dieser Form
nicht auf einem öffentlich erreichbaren Server betrieben werden.

## Lizenz

MIT – siehe [LICENSE](LICENSE).

### Verwendete Bibliotheken mit abweichender Lizenz

- [ELK.js](https://github.com/kieler/elkjs) (Baum-Layout) – Eclipse Public License 2.0.
  Wird unverändert als Bibliothek eingebunden; Quelltext und Lizenz siehe Projektseite.

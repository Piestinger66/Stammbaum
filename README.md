# Stammbaum

Lokale App zum Erfassen, Verwalten und Darstellen eines Familienstammbaums.
Läuft komplett auf dem eigenen Rechner (Server + Datenbank), Bedienung im Browser.

- Entscheidungen und Architektur: [docs/design.md](docs/design.md)
- Funktionsumfang und Fortschritt: [ROADMAP.md](ROADMAP.md)

## Entwicklung

Voraussetzung: [uv](https://docs.astral.sh/uv/)

    cd backend
    uv sync                              # Abhängigkeiten installieren
    uv run pytest                        # Tests
    uv run python -m stammbaum.seed      # Testdaten laden
    uv run python -m stammbaum           # Server starten → http://127.0.0.1:8000/docs

## Bekannte Grenzen

Die App hat **keine Anmeldung** und lauscht nur auf `127.0.0.1`. Sie darf in dieser Form
nicht auf einem öffentlich erreichbaren Server betrieben werden.

## Lizenz

MIT – siehe [LICENSE](LICENSE).

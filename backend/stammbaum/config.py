"""Pfade und Netzwerk-Einstellungen."""

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"
# Programmsymbol: Desktop-Verknüpfung, Fenster/Taskleiste und Browser-Tab (eine Quelle).
ICON_PATH = Path(__file__).resolve().parent / "assets" / "stammbaum.ico"

# Nur lokal erreichbar – die App hat keine Anmeldung (siehe docs/design.md).
HOST = "127.0.0.1"
PORT = 8000


@dataclass(frozen=True)
class TreePaths:
    """Pfade EINES Stammbaums (Plan 10): Ordner mit Datenbank, Fotos und Sicherungen – genau
    das, was früher direkt in data/ lag. Gleiche Eigenschaftsnamen wie bisher bei Settings,
    damit Sicherung, Wiederherstellen und Fotos unverändert weiterarbeiten."""

    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "stammbaum.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def photo_dir(self) -> Path:
        return self.data_dir / "photos"


@dataclass(frozen=True)
class Settings:
    """Wurzel-Datenordner. Übergreifend: Doppelstart-Sperre, Logs, zuletzt geöffneter Baum,
    Sicherungen gelöschter Bäume; die Bäume selbst liegen in trees_dir."""

    data_dir: Path
    frontend_dir: Path | None = None  # gebautes Frontend (npm run build); None = keins

    @property
    def trees_dir(self) -> Path:
        return self.data_dir / "baeume"

    @property
    def deleted_dir(self) -> Path:
        return self.data_dir / "geloeschte-baeume"

    @property
    def program_file(self) -> Path:
        return self.data_dir / "programm.json"

    # Bis Schritt 3 (Workspace) nutzt die App weiter die alte Ablage direkt in data_dir.
    @property
    def db_path(self) -> Path:
        return self.data_dir / "stammbaum.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def photo_dir(self) -> Path:
        return self.data_dir / "photos"


def load_settings() -> Settings:
    """Datenverzeichnis aus STAMMBAUM_DATA_DIR, sonst <Projekt>/data."""
    return Settings(
        data_dir=Path(os.environ.get("STAMMBAUM_DATA_DIR", DEFAULT_DATA_DIR)),
        frontend_dir=DEFAULT_FRONTEND_DIR,
    )

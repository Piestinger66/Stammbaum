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
class Settings:
    data_dir: Path
    frontend_dir: Path | None = None  # gebautes Frontend (npm run build); None = keins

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

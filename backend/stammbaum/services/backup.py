"""Sicherung der SQLite-Datenbank.

Nutzt die Backup-API von SQLite statt einer Dateikopie: Die ist auch dann konsistent,
wenn gerade eine Verbindung offen ist oder geschrieben wird.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import Engine


def create_backup(engine: Engine, backup_dir: Path, now: datetime | None = None) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = backup_dir / f"stammbaum-{stamp}.db"

    source = engine.raw_connection()
    try:
        destination = sqlite3.connect(target)
        try:
            source.driver_connection.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()
    return target

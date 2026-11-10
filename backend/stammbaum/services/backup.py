"""Sicherung: Datenbank und Fotos in einem ZIP.

Die Datenbank wird über die Backup-API von SQLite kopiert statt als Datei: Die Kopie ist
auch dann konsistent, wenn gerade eine Verbindung offen ist oder geschrieben wird.
"""

import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import Engine


def _copy_database(engine: Engine, target: Path) -> None:
    source = engine.raw_connection()
    try:
        destination = sqlite3.connect(target)
        try:
            source.driver_connection.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()


def create_backup(
    engine: Engine, backup_dir: Path, photo_dir: Path, now: datetime | None = None
) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = backup_dir / f"stammbaum-{stamp}.zip"
    db_copy = backup_dir / f"stammbaum-{stamp}.db.tmp"

    try:
        _copy_database(engine, db_copy)
        # Fotos sind bereits komprimiert (JPEG/PNG/WebP) → nur die DB wird gepackt.
        with zipfile.ZipFile(target, "w") as archive:
            archive.write(db_copy, "stammbaum.db", compress_type=zipfile.ZIP_DEFLATED)
            if photo_dir.is_dir():
                for photo in sorted(photo_dir.iterdir()):
                    if photo.is_file():
                        archive.write(photo, f"photos/{photo.name}")
    finally:
        db_copy.unlink(missing_ok=True)
    return target

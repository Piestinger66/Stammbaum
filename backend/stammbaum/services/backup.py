"""Sicherung: Datenbank und Fotos in einem ZIP.

Die Datenbank wird über die Backup-API von SQLite kopiert statt als Datei: Die Kopie ist
auch dann konsistent, wenn gerade eine Verbindung offen ist oder geschrieben wird.
"""

import re
import sqlite3
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import Engine

# stammbaum-<Datum>-<Uhrzeit>[-<Zähler>][-<Anlass>].zip – Zähler nur, wenn in derselben Sekunde
# schon eine Sicherung entstand; Anlass z. B. „vor-loeschen“ (ohne = von Hand erstellt).
BACKUP_NAME = re.compile(r"^stammbaum-(\d{8})-(\d{6})(?:-(\d+))?(?:-([a-z]+(?:-[a-z]+)*))?\.zip$")
_REASON = re.compile(r"^[a-z]+(?:-[a-z]+)*$")


@dataclass(frozen=True)
class BackupInfo:
    name: str
    created: datetime
    reason: str | None  # None = von Hand erstellt
    size: int  # Bytes
    persons: int | None  # None = Sicherung unlesbar/beschädigt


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


def _free_name(backup_dir: Path, stamp: str, reason: str | None) -> Path:
    """Nie eine vorhandene Sicherung überschreiben: in derselben Sekunde -2, -3 … anhängen."""
    suffix = f"-{reason}" if reason else ""
    target = backup_dir / f"stammbaum-{stamp}{suffix}.zip"
    counter = 2
    while target.exists():
        target = backup_dir / f"stammbaum-{stamp}-{counter}{suffix}.zip"
        counter += 1
    return target


def create_backup(
    engine: Engine,
    backup_dir: Path,
    photo_dir: Path,
    now: datetime | None = None,
    reason: str | None = None,
) -> Path:
    """reason: Anlass im Dateinamen, z. B. „vor-loeschen“; None = von Hand erstellt."""
    if reason is not None and not _REASON.match(reason):
        raise ValueError(f"Ungültiger Anlass für eine Sicherung: {reason!r}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = _free_name(backup_dir, stamp, reason)
    db_copy = target.with_suffix(".db.tmp")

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


def _count_persons(zip_path: Path) -> int | None:
    """Personen in der Datenbank einer Sicherung – None, wenn sie sich nicht lesen lässt."""
    try:
        with zipfile.ZipFile(zip_path) as archive, tempfile.TemporaryDirectory() as tmp:
            archive.extract("stammbaum.db", tmp)
            connection = sqlite3.connect(Path(tmp) / "stammbaum.db")
            try:
                return connection.execute("SELECT COUNT(*) FROM person").fetchone()[0]
            finally:
                connection.close()
    except (zipfile.BadZipFile, KeyError, sqlite3.Error, OSError):
        return None


def list_backups(backup_dir: Path) -> list[BackupInfo]:
    """Alle Sicherungen (nur ZIPs nach Namensmuster), neueste zuerst."""
    if not backup_dir.is_dir():
        return []
    found: list[tuple[datetime, int, BackupInfo]] = []
    for path in backup_dir.iterdir():
        match = BACKUP_NAME.match(path.name)
        if not match or not path.is_file():
            continue
        date, time, counter, reason = match.groups()
        created = datetime.strptime(date + time, "%Y%m%d%H%M%S")
        info = BackupInfo(
            name=path.name,
            created=created,
            reason=reason,
            size=path.stat().st_size,
            persons=_count_persons(path),
        )
        found.append((created, int(counter or 1), info))  # ohne Zähler = erste der Sekunde
    found.sort(key=lambda entry: entry[:2], reverse=True)
    return [info for *_, info in found]

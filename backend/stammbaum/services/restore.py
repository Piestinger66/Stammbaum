"""Sicherung wiederherstellen (Plan 8).

Grundsatz: Erst wird alles in einem Arbeitsordner vorbereitet und geprüft – dabei ändert sich
an den laufenden Daten nichts. Eine Sicherung kann von außen kommen (USB-Stick, Cloud) und ist
deshalb wie eine fremde Datei zu behandeln: keine Pfade außerhalb des Arbeitsordners, keine
riesigen entpackten Größen, nur bekannte Dateinamen.
"""

import re
import secrets
import shutil
import sqlite3
import zipfile
from pathlib import Path, PurePosixPath

from sqlalchemy import Engine

from stammbaum.config import TreePaths
from stammbaum.db.migrate import known_revisions, upgrade_to_head
from stammbaum.errors import DomainError
from stammbaum.services.backup import create_backup

# Obergrenze für die entpackte Größe aller Einträge (Schutz vor „Zip-Bomben“). Eine echte
# Sicherung ist wenige MB groß; 2 GB lassen viel Luft für Fotos.
MAX_UNPACKED_BYTES = 2 * 1024**3

DB_ENTRY = "stammbaum.db"
PHOTO_PREFIX = "photos/"
# Dateinamen in data/photos: Foto „<Person>-<Token>.<ext>“, Vorschau „….thumb.jpg“,
# Hintergrund „bg<Ansicht>-<Token>.<ext>“, Scan „sc<Beleg>-<Token>.<ext>“ + Vorschau
# (siehe services/photos.py, services/backgrounds.py, services/scans.py).
MEDIA_NAME = re.compile(
    r"^(?:(?:sc)?\d+-[0-9a-f]{8}(?:\.thumb\.jpg|\.(?:jpg|png|webp))"
    r"|bg\d+-[0-9a-f]{8}\.(?:jpg|png|webp))$"
)
REQUIRED_TABLES = {"person", "family", "alembic_version"}
UNEXPECTED_STRUCTURE = (
    "Die Sicherung enthält eine unerwartete Datenbank-Struktur und wird nicht verwendet."
)


def _is_unsafe(name: str) -> bool:
    """Absolute Pfade, Laufwerksbuchstaben und „..“ würden aus dem Arbeitsordner führen."""
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        return True
    return ".." in PurePosixPath(normalized).parts


def _check_archive(archive: zipfile.ZipFile) -> None:
    infos = archive.infolist()
    if any(_is_unsafe(info.filename) for info in infos):
        raise DomainError(
            "unsafe_backup", "Die Sicherung enthält ungültige Dateipfade und wird nicht verwendet."
        )
    if sum(info.file_size for info in infos) > MAX_UNPACKED_BYTES:
        raise DomainError("backup_too_large", "Die Sicherung ist entpackt zu groß.")
    if DB_ENTRY not in archive.namelist():
        raise DomainError("invalid_backup", "Die Datei enthält keine Datenbank eines Stammbaums.")


def _copy_entry(archive: zipfile.ZipFile, name: str, target: Path) -> None:
    with archive.open(name) as source, open(target, "wb") as destination:
        shutil.copyfileobj(source, destination)


def _check_database(db_path: Path) -> None:
    try:
        connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("integrity_check")
            tables = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            # Das eigene Schema hat weder Trigger noch Views. Ablehnen schon HIER, vor der
            # Migration: Deren DELETE/UPDATE würde präparierte Trigger sonst auslösen (F6).
            foreign_code = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type IN ('trigger', 'view') LIMIT 1"
            ).fetchone()
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise DomainError(
            "invalid_backup", "Die Datenbank in der Sicherung ist beschädigt."
        ) from exc
    if not REQUIRED_TABLES <= tables:
        raise DomainError("invalid_backup", "Die Sicherung enthält keine Stammbaum-Datenbank.")
    if foreign_code:
        raise DomainError("invalid_backup", UNEXPECTED_STRUCTURE)


def prepare_restore(zip_path: Path, work_dir: Path) -> Path:
    """Prüft die Sicherung und entpackt sie nach work_dir (stammbaum.db + photos/).

    Liefert den Pfad der geprüften Datenbank. Unbekannte Einträge werden ignoriert. Bei einem
    Fehler wird work_dir wieder entfernt und ein DomainError mit verständlicher Meldung geworfen.
    """
    work_dir.mkdir(parents=True)
    try:
        try:
            archive = zipfile.ZipFile(zip_path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise DomainError(
                "invalid_backup", "Die Datei ist keine Stammbaum-Sicherung (kein ZIP-Archiv)."
            ) from exc
        with archive:
            _check_archive(archive)
            db_path = work_dir / DB_ENTRY
            _copy_entry(archive, DB_ENTRY, db_path)
            photo_dir = work_dir / "photos"
            photo_dir.mkdir()
            for name in archive.namelist():
                media = name.removeprefix(PHOTO_PREFIX)
                if name.startswith(PHOTO_PREFIX) and MEDIA_NAME.match(media):
                    _copy_entry(archive, name, photo_dir / media)
        _check_database(db_path)
        return db_path
    except BaseException:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise


def _check_revision(db_path: Path) -> None:
    connection = sqlite3.connect(db_path)
    try:
        revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    finally:
        connection.close()
    if revision is None or revision[0] not in known_revisions():
        raise DomainError(
            "newer_backup",
            "Die Sicherung stammt aus einer neueren Programmversion und kann hier nicht "
            "wiederhergestellt werden.",
        )


def _schema(connection: sqlite3.Connection) -> tuple[set[tuple[str, str, str]], dict[str, set]]:
    """Alle Schema-Objekte (Art, Name, Tabelle) und die Spalten jeder Tabelle mit Name, Typ,
    NOT NULL, Default, Primärschlüssel und „hidden“ (berechnete Spalten) – gleiche Namen allein
    reichen nicht, ein Default könnte sonst eigenen Code mitbringen."""
    objects = set(
        connection.execute(
            "SELECT type, name, tbl_name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
    )
    columns = {
        name: {row[1:] for row in connection.execute(f'PRAGMA table_xinfo("{name}")')}
        for kind, name, _ in objects
        if kind == "table"
    }
    return objects, columns


def _check_schema(db_path: Path, engine: Engine) -> None:
    """Die migrierte Sicherung muss genau dieselbe Struktur haben wie die laufende Datenbank
    (beide stehen jetzt auf demselben Schema-Stand). So kann eine präparierte Sicherung keine
    Trigger, Views oder zusätzlichen Tabellen/Spalten in die laufende Datenbank schmuggeln –
    die Backup-API kopiert das Schema nämlich 1:1 mit."""
    backup = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    backup.execute("PRAGMA trusted_schema = OFF")  # nichts aus dem fremden Schema ausführen
    live = engine.raw_connection()
    try:
        expected = _schema(live.driver_connection)
        actual = _schema(backup)
    finally:
        backup.close()
        live.close()
    if actual != expected:
        raise DomainError("invalid_backup", UNEXPECTED_STRUCTURE)


def _copy_into_live_database(source: Path, engine: Engine) -> None:
    """Kopiert über die SQLite-Backup-API **in** die geöffnete Datenbank – ohne Dateitausch,
    daher keine Probleme mit gesperrten Dateien unter Windows. Der Vorgang ist atomar: Er
    gelingt ganz oder ändert die Zieldatenbank nicht."""
    destination = engine.raw_connection()
    try:
        connection = sqlite3.connect(source)
        try:
            connection.backup(destination.driver_connection)
        finally:
            connection.close()
    finally:
        destination.close()


def prepare_checked_copy(zip_path: Path, work_dir: Path, reference: Engine) -> Path:
    """Gemeinsame Prüfkette für „Wiederherstellen“ und „Aus Sicherung anlegen“ (Plan 10):
    entpacken und prüfen, Schema-Version prüfen, Kopie auf den aktuellen Stand migrieren,
    Struktur mit einer Datenbank auf aktuellem Stand (reference) vergleichen.

    Liefert den Pfad der geprüften Datenbank in work_dir (daneben photos/). Aufräumen von
    work_dir ist Sache des Aufrufers."""
    db_path = prepare_restore(zip_path, work_dir)
    _check_revision(db_path)
    upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
    _check_schema(db_path, reference)
    return db_path


def replace_tree_data(
    engine: Engine, paths: TreePaths, db_path: Path, new_photo_dir: Path, reason: str
) -> str:
    """Ersetzt Datenbank und Fotos eines Baums durch eine geprüfte Kopie und liefert den Namen
    der Sicherheitskopie. Gemeinsam für Wiederherstellen und „Testfamilie laden“ (Plan 11).

    Funktioniert auch beim geöffneten Baum (Windows sperrt dessen Datenbank-Datei): Die Daten
    werden über die SQLite-Backup-API IN die geöffnete Datenbank kopiert. Reihenfolge:
    1. Sicherheitskopie des jetzigen Stands (Anlass reason), 2. Fotoordner tauschen
    (new_photo_dir wird verschoben, muss auf demselben Laufwerk liegen), 3. Datenbank
    hineinkopieren – scheitert das, kommt der alte Fotoordner zurück.
    """
    old_photos = paths.data_dir / f"photos-alt-{secrets.token_hex(4)}"
    photo_dir = paths.photo_dir
    try:
        safety = create_backup(engine, paths.backup_dir, photo_dir, reason=reason)

        had_photos = photo_dir.exists()
        if had_photos:
            photo_dir.rename(old_photos)  # scheitert das, ist noch nichts verändert
        try:
            new_photo_dir.rename(photo_dir)
            _copy_into_live_database(db_path, engine)
        except Exception as exc:
            shutil.rmtree(photo_dir, ignore_errors=True)
            if had_photos:
                old_photos.rename(photo_dir)
            raise DomainError(
                "restore_failed",
                f"Die Daten konnten nicht übernommen werden ({exc}). "
                "Die bisherigen Daten sind unverändert.",
            ) from exc
        # Verbindungen im Pool könnten noch das alte Schema zwischengespeichert haben.
        engine.dispose()
        return safety.name
    finally:
        shutil.rmtree(old_photos, ignore_errors=True)


def restore_backup(engine: Engine, settings: TreePaths, zip_path: Path) -> str:
    """Stellt eine Sicherung wieder her und liefert den Namen der Sicherheitskopie.

    Erst prüfen und vorbereiten (prepare_checked_copy) – dabei ändert sich an den laufenden
    Daten nichts –, dann ersetzen (replace_tree_data, mit Sicherheitskopie und Rücksprung).
    """
    work_dir = settings.data_dir / f"restore-{secrets.token_hex(4)}"
    try:
        db_path = prepare_checked_copy(zip_path, work_dir, engine)
        return replace_tree_data(
            engine, settings, db_path, work_dir / "photos", reason="vor-wiederherstellen"
        )
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)

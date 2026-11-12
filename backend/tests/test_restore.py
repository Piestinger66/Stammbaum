"""Sicherung wiederherstellen (Plan 8): Prüfen, Entpacken, Austauschen."""

import sqlite3
import zipfile

import pytest
from alembic import command

from stammbaum.db.migrate import alembic_config, known_revisions
from stammbaum.db.session import make_engine
from stammbaum.errors import DomainError
from stammbaum.services import restore
from stammbaum.services.backup import create_backup


def make_zip(path, entries):
    """ZIP mit beliebigen Einträgen {Name: Bytes} – auch bösartigen Namen."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


@pytest.fixture
def real_db(client, make_person, settings, tmp_path):
    """Bytes einer echten Stammbaum-Datenbank mit einer Person (aus einer Sicherung)."""
    make_person("Karl", "Berger")
    engine = make_engine(settings.db_url)
    backup = create_backup(engine, settings.backup_dir, settings.photo_dir)
    engine.dispose()
    with zipfile.ZipFile(backup) as archive:
        return archive.read("stammbaum.db")


def prepare(zip_path, tmp_path):
    return restore.prepare_restore(zip_path, tmp_path / "arbeit")


def code_of(excinfo):
    return excinfo.value.code


# --- Was abgelehnt wird -------------------------------------------------------------


def test_not_a_zip(tmp_path):
    path = tmp_path / "x.zip"
    path.write_bytes(b"kein zip")
    with pytest.raises(DomainError) as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "invalid_backup"


def test_zip_without_database(tmp_path):
    path = make_zip(tmp_path / "x.zip", {"photos/1-abcdef12.jpg": b"bild"})
    with pytest.raises(DomainError, match="keine Datenbank") as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "invalid_backup"


@pytest.mark.parametrize(
    "bad_name",
    ["../boese.txt", "photos/../../boese.txt", "/etc/boese", "C:/boese.txt", "\\\\server\\x"],
)
def test_unsafe_paths_are_rejected(tmp_path, real_db, bad_name):
    path = make_zip(tmp_path / "x.zip", {"stammbaum.db": real_db, bad_name: b"x"})
    with pytest.raises(DomainError) as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "unsafe_backup"
    assert not (tmp_path / "boese.txt").exists()


def test_too_large_when_unpacked(tmp_path, real_db, monkeypatch):
    monkeypatch.setattr(restore, "MAX_UNPACKED_BYTES", 10)
    path = make_zip(tmp_path / "x.zip", {"stammbaum.db": real_db})
    with pytest.raises(DomainError) as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "backup_too_large"


def test_foreign_database(tmp_path):
    foreign = tmp_path / "fremd.db"
    connection = sqlite3.connect(foreign)
    connection.execute("CREATE TABLE kunden (id INTEGER)")
    connection.commit()
    connection.close()
    path = make_zip(tmp_path / "x.zip", {"stammbaum.db": foreign.read_bytes()})
    with pytest.raises(DomainError, match="keine Stammbaum-Datenbank") as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "invalid_backup"


def test_damaged_database(tmp_path):
    path = make_zip(tmp_path / "x.zip", {"stammbaum.db": b"SQLite format 3\x00" + b"\xff" * 500})
    with pytest.raises(DomainError) as excinfo:
        prepare(path, tmp_path)
    assert code_of(excinfo) == "invalid_backup"


# --- Was übernommen wird --------------------------------------------------------------


def test_valid_backup_is_unpacked(tmp_path, real_db):
    entries = {
        "stammbaum.db": real_db,
        "photos/5-03e929ca.jpg": b"foto",
        "photos/5-03e929ca.thumb.jpg": b"vorschau",
        "photos/7-0a1b2c3d.png": b"png",
        "photos/bg2-1234abcd.webp": b"hintergrund",
        # Wird ignoriert: unbekannte Namen, Unterordner, Dateien außerhalb von photos/
        "photos/programm.exe": b"x",
        "photos/sub/5-03e929ca.jpg": b"x",
        "notizen.txt": b"x",
    }
    path = make_zip(tmp_path / "x.zip", entries)

    db_path = prepare(path, tmp_path)

    assert db_path == tmp_path / "arbeit" / "stammbaum.db"
    connection = sqlite3.connect(db_path)
    assert connection.execute("SELECT given_names FROM person").fetchall() == [("Karl",)]
    connection.close()
    photos = tmp_path / "arbeit" / "photos"
    assert sorted(p.name for p in photos.iterdir()) == [
        "5-03e929ca.jpg",
        "5-03e929ca.thumb.jpg",
        "7-0a1b2c3d.png",
        "bg2-1234abcd.webp",
    ]
    assert (photos / "5-03e929ca.jpg").read_bytes() == b"foto"
    assert sorted(p.name for p in (tmp_path / "arbeit").iterdir()) == ["photos", "stammbaum.db"]


def test_backup_without_photos(tmp_path, real_db):
    path = make_zip(tmp_path / "x.zip", {"stammbaum.db": real_db})
    prepare(path, tmp_path)
    assert list((tmp_path / "arbeit" / "photos").iterdir()) == []


# --- Wiederherstellen insgesamt -------------------------------------------------------

PHOTO = "1-abcdef12.jpg"


def names(client):
    return [p["given_names"] for p in client.get("/api/persons").json()]


def leftovers(settings):
    """Arbeitsordner, die nach dem Wiederherstellen nicht liegen bleiben dürfen."""
    return [
        p.name
        for p in settings.data_dir.iterdir()
        if p.name.startswith(("restore-", "photos-alt-"))
    ]


def backup_now(client, settings, reason=None):
    return create_backup(
        client.app.state.engine, settings.backup_dir, settings.photo_dir, reason=reason
    )


@pytest.fixture
def karl_backup(client, make_person, settings):
    """Sicherung mit Karl und einem Foto; danach wird der Stand verändert."""
    make_person("Karl", "Berger")
    settings.photo_dir.mkdir()
    (settings.photo_dir / PHOTO).write_bytes(b"altes foto")
    backup = backup_now(client, settings)
    make_person("Hedwig", "Berger")
    (settings.photo_dir / PHOTO).write_bytes(b"neues foto")
    (settings.photo_dir / "2-12345678.jpg").write_bytes(b"neu dazu")
    return backup


def restore_now(client, settings, zip_path):
    return restore.restore_backup(client.app.state.engine, settings, zip_path)


def test_restore_brings_back_data_and_photos(client, settings, karl_backup, tmp_path):
    safety = restore_now(client, settings, karl_backup)

    assert names(client) == ["Karl"]
    assert sorted(p.name for p in settings.photo_dir.iterdir()) == [PHOTO]
    assert (settings.photo_dir / PHOTO).read_bytes() == b"altes foto"
    assert leftovers(settings) == []
    # Die Sicherheitskopie enthält den Stand davor – das Wiederherstellen ist umkehrbar.
    assert safety.endswith("-vor-wiederherstellen.zip")
    restore_now(client, settings, settings.backup_dir / safety)
    assert names(client) == ["Karl", "Hedwig"]
    assert (settings.photo_dir / PHOTO).read_bytes() == b"neues foto"


def test_restore_older_version_is_migrated(client, settings, karl_backup, tmp_path):
    # Datenbank der Sicherung um eine Migration zurückdrehen = Sicherung einer älteren Version.
    old_db = tmp_path / "alt" / "stammbaum.db"
    old_db.parent.mkdir()
    with zipfile.ZipFile(karl_backup) as archive:
        old_db.write_bytes(archive.read("stammbaum.db"))
    command.downgrade(alembic_config(f"sqlite:///{old_db.as_posix()}"), "-1")
    old_zip = make_zip(tmp_path / "alt.zip", {"stammbaum.db": old_db.read_bytes()})

    restore_now(client, settings, old_zip)

    assert names(client) == ["Karl"]
    assert client.get("/api/views").status_code == 200  # neue Spalten sind wieder da


def test_restore_newer_version_is_refused(client, settings, karl_backup, tmp_path):
    new_db = tmp_path / "neu.db"
    with zipfile.ZipFile(karl_backup) as archive:
        new_db.write_bytes(archive.read("stammbaum.db"))
    connection = sqlite3.connect(new_db)
    connection.execute("UPDATE alembic_version SET version_num = 'ffffffffffff'")
    connection.commit()
    connection.close()
    new_zip = make_zip(tmp_path / "neu.zip", {"stammbaum.db": new_db.read_bytes()})
    backups_before = sorted(p.name for p in settings.backup_dir.iterdir())

    with pytest.raises(DomainError, match="neueren Programmversion") as excinfo:
        restore_now(client, settings, new_zip)

    assert code_of(excinfo) == "newer_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert sorted(p.name for p in settings.backup_dir.iterdir()) == backups_before
    assert leftovers(settings) == []


def test_failed_database_step_rolls_back_photos(client, settings, karl_backup, monkeypatch):
    def broken(*args):
        raise sqlite3.OperationalError("Festplatte voll")

    monkeypatch.setattr(restore, "_copy_into_live_database", broken)

    with pytest.raises(DomainError) as excinfo:
        restore_now(client, settings, karl_backup)

    assert code_of(excinfo) == "restore_failed"
    assert names(client) == ["Karl", "Hedwig"]
    assert (settings.photo_dir / PHOTO).read_bytes() == b"neues foto"
    assert (settings.photo_dir / "2-12345678.jpg").is_file()
    assert leftovers(settings) == []


def test_restore_without_photo_dir(client, make_person, settings):
    make_person("Karl")
    backup = backup_now(client, settings)
    restore_now(client, settings, backup)
    assert names(client) == ["Karl"]
    assert list(settings.photo_dir.iterdir()) == []


def test_known_revisions_contains_current_head(client, settings):
    connection = sqlite3.connect(settings.db_path)
    head = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
    connection.close()
    assert head in known_revisions()


def test_failed_photo_swap_keeps_old_photos(client, settings, karl_backup, monkeypatch):
    """Scheitert das Einsetzen der neuen Fotos, kommt der alte Ordner zurück."""
    real_rename = type(settings.photo_dir).rename

    def rename(self, target):
        if self.name == "photos" and self.parent.name.startswith("restore-"):
            raise PermissionError("Datei in Benutzung")
        return real_rename(self, target)

    monkeypatch.setattr(type(settings.photo_dir), "rename", rename)

    with pytest.raises(DomainError) as excinfo:
        restore_now(client, settings, karl_backup)

    assert code_of(excinfo) == "restore_failed"
    assert (settings.photo_dir / PHOTO).read_bytes() == b"neues foto"
    assert names(client) == ["Karl", "Hedwig"]
    assert leftovers(settings) == []


# --- Fremde Schema-Objekte (Sicherheitsprüfung) --------------------------------------


@pytest.mark.parametrize(
    "extra_sql",
    [
        # Trigger würde nach dem Wiederherstellen bei jeder neuen Person alle Familien löschen.
        "CREATE TRIGGER boese AFTER INSERT ON person BEGIN DELETE FROM family; END",
        "CREATE VIEW boese AS SELECT * FROM person",
        "CREATE TABLE boese (id INTEGER)",
        "ALTER TABLE person ADD COLUMN boese TEXT",
    ],
)
def test_unexpected_schema_objects_are_refused(client, settings, karl_backup, tmp_path, extra_sql):
    bad_db = tmp_path / "boese.db"
    with zipfile.ZipFile(karl_backup) as archive:
        bad_db.write_bytes(archive.read("stammbaum.db"))
    connection = sqlite3.connect(bad_db)
    connection.execute(extra_sql)
    connection.commit()
    connection.close()
    bad_zip = make_zip(tmp_path / "boese.zip", {"stammbaum.db": bad_db.read_bytes()})
    backups_before = sorted(p.name for p in settings.backup_dir.iterdir())

    with pytest.raises(DomainError, match="unerwartete") as excinfo:
        restore_now(client, settings, bad_zip)

    assert code_of(excinfo) == "invalid_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert sorted(p.name for p in settings.backup_dir.iterdir()) == backups_before
    assert leftovers(settings) == []

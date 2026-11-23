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
def real_db(client, make_person, tree_paths, tmp_path):
    """Bytes einer echten Stammbaum-Datenbank mit einer Person (aus einer Sicherung)."""
    make_person("Karl", "Berger")
    engine = make_engine(tree_paths.db_url)
    backup = create_backup(engine, tree_paths.backup_dir, tree_paths.photo_dir)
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


def leftovers(tree_paths):
    """Arbeitsordner, die nach dem Wiederherstellen nicht liegen bleiben dürfen."""
    return [
        p.name
        for p in tree_paths.data_dir.iterdir()
        if p.name.startswith(("restore-", "photos-alt-"))
    ]


def backup_now(client, tree_paths, reason=None):
    return create_backup(
        client.app.state.trees.current.engine,
        tree_paths.backup_dir,
        tree_paths.photo_dir,
        reason=reason,
    )


@pytest.fixture
def karl_backup(client, make_person, tree_paths):
    """Sicherung mit Karl und einem Foto; danach wird der Stand verändert."""
    make_person("Karl", "Berger")
    tree_paths.photo_dir.mkdir()
    (tree_paths.photo_dir / PHOTO).write_bytes(b"altes foto")
    backup = backup_now(client, tree_paths)
    make_person("Hedwig", "Berger")
    (tree_paths.photo_dir / PHOTO).write_bytes(b"neues foto")
    (tree_paths.photo_dir / "2-12345678.jpg").write_bytes(b"neu dazu")
    return backup


def restore_now(client, tree_paths, zip_path):
    return restore.restore_backup(client.app.state.trees.current.engine, tree_paths, zip_path)


def test_restore_brings_back_data_and_photos(client, tree_paths, karl_backup, tmp_path):
    safety = restore_now(client, tree_paths, karl_backup)

    assert names(client) == ["Karl"]
    assert sorted(p.name for p in tree_paths.photo_dir.iterdir()) == [PHOTO]
    assert (tree_paths.photo_dir / PHOTO).read_bytes() == b"altes foto"
    assert leftovers(tree_paths) == []
    # Die Sicherheitskopie enthält den Stand davor – das Wiederherstellen ist umkehrbar.
    assert safety.endswith("-vor-wiederherstellen.zip")
    restore_now(client, tree_paths, tree_paths.backup_dir / safety)
    assert names(client) == ["Karl", "Hedwig"]
    assert (tree_paths.photo_dir / PHOTO).read_bytes() == b"neues foto"


def test_restore_older_version_is_migrated(client, tree_paths, karl_backup, tmp_path):
    # Datenbank der Sicherung um eine Migration zurückdrehen = Sicherung einer älteren Version.
    old_db = tmp_path / "alt" / "stammbaum.db"
    old_db.parent.mkdir()
    with zipfile.ZipFile(karl_backup) as archive:
        old_db.write_bytes(archive.read("stammbaum.db"))
    command.downgrade(alembic_config(f"sqlite:///{old_db.as_posix()}"), "-1")
    old_zip = make_zip(tmp_path / "alt.zip", {"stammbaum.db": old_db.read_bytes()})

    restore_now(client, tree_paths, old_zip)

    assert names(client) == ["Karl"]
    assert client.get("/api/views").status_code == 200  # neue Spalten sind wieder da


def test_restore_newer_version_is_refused(client, tree_paths, karl_backup, tmp_path):
    new_db = tmp_path / "neu.db"
    with zipfile.ZipFile(karl_backup) as archive:
        new_db.write_bytes(archive.read("stammbaum.db"))
    connection = sqlite3.connect(new_db)
    connection.execute("UPDATE alembic_version SET version_num = 'ffffffffffff'")
    connection.commit()
    connection.close()
    new_zip = make_zip(tmp_path / "neu.zip", {"stammbaum.db": new_db.read_bytes()})
    backups_before = sorted(p.name for p in tree_paths.backup_dir.iterdir())

    with pytest.raises(DomainError, match="neueren Programmversion") as excinfo:
        restore_now(client, tree_paths, new_zip)

    assert code_of(excinfo) == "newer_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert sorted(p.name for p in tree_paths.backup_dir.iterdir()) == backups_before
    assert leftovers(tree_paths) == []


def test_failed_database_step_rolls_back_photos(client, tree_paths, karl_backup, monkeypatch):
    def broken(*args):
        raise sqlite3.OperationalError("Festplatte voll")

    monkeypatch.setattr(restore, "_copy_into_live_database", broken)

    with pytest.raises(DomainError) as excinfo:
        restore_now(client, tree_paths, karl_backup)

    assert code_of(excinfo) == "restore_failed"
    assert names(client) == ["Karl", "Hedwig"]
    assert (tree_paths.photo_dir / PHOTO).read_bytes() == b"neues foto"
    assert (tree_paths.photo_dir / "2-12345678.jpg").is_file()
    assert leftovers(tree_paths) == []


def test_restore_without_photo_dir(client, make_person, tree_paths):
    make_person("Karl")
    backup = backup_now(client, tree_paths)
    restore_now(client, tree_paths, backup)
    assert names(client) == ["Karl"]
    assert list(tree_paths.photo_dir.iterdir()) == []


def test_known_revisions_contains_current_head(client, tree_paths):
    connection = sqlite3.connect(tree_paths.db_path)
    head = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
    connection.close()
    assert head in known_revisions()


def test_failed_photo_swap_keeps_old_photos(client, tree_paths, karl_backup, monkeypatch):
    """Scheitert das Einsetzen der neuen Fotos, kommt der alte Ordner zurück."""
    real_rename = type(tree_paths.photo_dir).rename

    def rename(self, target):
        if self.name == "photos" and self.parent.name.startswith("restore-"):
            raise PermissionError("Datei in Benutzung")
        return real_rename(self, target)

    monkeypatch.setattr(type(tree_paths.photo_dir), "rename", rename)

    with pytest.raises(DomainError) as excinfo:
        restore_now(client, tree_paths, karl_backup)

    assert code_of(excinfo) == "restore_failed"
    assert (tree_paths.photo_dir / PHOTO).read_bytes() == b"neues foto"
    assert names(client) == ["Karl", "Hedwig"]
    assert leftovers(tree_paths) == []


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
def test_unexpected_schema_objects_are_refused(
    client, tree_paths, karl_backup, tmp_path, extra_sql
):
    bad_db = tmp_path / "boese.db"
    with zipfile.ZipFile(karl_backup) as archive:
        bad_db.write_bytes(archive.read("stammbaum.db"))
    connection = sqlite3.connect(bad_db)
    connection.execute(extra_sql)
    connection.commit()
    connection.close()
    bad_zip = make_zip(tmp_path / "boese.zip", {"stammbaum.db": bad_db.read_bytes()})
    backups_before = sorted(p.name for p in tree_paths.backup_dir.iterdir())

    with pytest.raises(DomainError, match="unerwartete") as excinfo:
        restore_now(client, tree_paths, bad_zip)

    assert code_of(excinfo) == "invalid_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert sorted(p.name for p in tree_paths.backup_dir.iterdir()) == backups_before
    assert leftovers(tree_paths) == []


def test_triggers_are_refused_before_the_migration_runs(
    client, tree_paths, karl_backup, tmp_path, monkeypatch
):
    # F6: Die Migration einer älteren Sicherung löscht z. B. leere Familien – ein präparierter
    # Trigger liefe dabei mit (etwa regexp() mit katastrophalem Muster → Server hängt).
    # Trigger und Views müssen also schon VOR der Migration abgelehnt werden.
    old_db = tmp_path / "alt.db"
    with zipfile.ZipFile(karl_backup) as archive:
        old_db.write_bytes(archive.read("stammbaum.db"))
    command.downgrade(alembic_config(f"sqlite:///{old_db.as_posix()}"), "-1")
    connection = sqlite3.connect(old_db)
    connection.execute("CREATE TRIGGER boese BEFORE DELETE ON family BEGIN SELECT 1; END")
    connection.commit()
    connection.close()
    bad_zip = make_zip(tmp_path / "alt.zip", {"stammbaum.db": old_db.read_bytes()})

    def no_migration(_url):
        raise AssertionError("Migration lief auf einer Sicherung mit Trigger")

    monkeypatch.setattr(restore, "upgrade_to_head", no_migration)

    with pytest.raises(DomainError, match="unerwartete") as excinfo:
        restore_now(client, tree_paths, bad_zip)

    assert code_of(excinfo) == "invalid_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert leftovers(tree_paths) == []


@pytest.mark.parametrize(
    "value_column",
    [
        "value TEXT NOT NULL",  # anderer Typ
        "value JSON NOT NULL DEFAULT (regexp('a', 'a'))",  # Schema-Code im Default
    ],
    ids=["Typ", "Default"],
)
def test_same_column_names_with_other_definition_are_refused(
    client, tree_paths, karl_backup, tmp_path, value_column
):
    # Gleiche Spaltennamen reichen nicht: Typ und Default müssen auch stimmen.
    bad_db = tmp_path / "boese.db"
    with zipfile.ZipFile(karl_backup) as archive:
        bad_db.write_bytes(archive.read("stammbaum.db"))
    connection = sqlite3.connect(bad_db)
    connection.execute("DROP TABLE setting")
    connection.execute(
        f'CREATE TABLE setting ("key" VARCHAR(100) NOT NULL, {value_column}, PRIMARY KEY ("key"))'
    )
    connection.commit()
    connection.close()
    bad_zip = make_zip(tmp_path / "boese.zip", {"stammbaum.db": bad_db.read_bytes()})

    with pytest.raises(DomainError, match="unerwartete") as excinfo:
        restore_now(client, tree_paths, bad_zip)

    assert code_of(excinfo) == "invalid_backup"
    assert names(client) == ["Karl", "Hedwig"]
    assert leftovers(tree_paths) == []


def test_engine_does_not_trust_the_schema(tmp_path):
    # Schema-Code (Trigger, Views, Defaults) darf keine Python-Funktionen wie regexp() aufrufen.
    engine = make_engine(f"sqlite:///{(tmp_path / 'x.db').as_posix()}")
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA trusted_schema").scalar() == 0
    engine.dispose()


def test_restore_backup_from_before_places(client, tree_paths, make_person, tmp_path):
    """Plan 19: Eine Sicherung mit Ortstexten wird beim Wiederherstellen auf Orte umgestellt."""
    make_person("Karl", "Berger", birth_place="Ried", death_place="Linz")
    backup = backup_now(client, tree_paths)
    old_db = tmp_path / "alt" / "stammbaum.db"
    old_db.parent.mkdir()
    with zipfile.ZipFile(backup) as archive:
        old_db.write_bytes(archive.read("stammbaum.db"))
    command.downgrade(alembic_config(f"sqlite:///{old_db.as_posix()}"), "c3a7e5d2b918")
    con = sqlite3.connect(old_db)
    assert con.execute("SELECT birth_place, death_place FROM person").fetchone() == ("Ried", "Linz")
    con.close()
    old_zip = make_zip(tmp_path / "alt.zip", {"stammbaum.db": old_db.read_bytes()})

    restore_now(client, tree_paths, old_zip)

    (person,) = client.get("/api/tree").json()["persons"]
    assert (person["birth_place"], person["death_place"]) == ("Ried", "Linz")
    assert person["birth_place_id"] is not None


def test_restore_backup_from_before_research(client, tree_paths, make_person, tmp_path):
    """Plan 20: Eine Sicherung ohne Aufgaben-Tabelle wird beim Wiederherstellen ergänzt."""
    make_person("Karl", "Berger")
    backup = backup_now(client, tree_paths)
    old_db = tmp_path / "alt" / "stammbaum.db"
    old_db.parent.mkdir()
    with zipfile.ZipFile(backup) as archive:
        old_db.write_bytes(archive.read("stammbaum.db"))
    command.downgrade(alembic_config(f"sqlite:///{old_db.as_posix()}"), "26a14c3d44a9")
    con = sqlite3.connect(old_db)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    assert "research_task" not in tables
    old_zip = make_zip(tmp_path / "alt.zip", {"stammbaum.db": old_db.read_bytes()})

    restore_now(client, tree_paths, old_zip)

    (person,) = client.get("/api/tree").json()["persons"]
    assert person["open_tasks"] == 0
    created = client.post("/api/research", json={"title": "A", "person_id": person["id"]})
    assert created.status_code == 201

import sqlite3
import zipfile
from datetime import datetime

from stammbaum.db.session import make_engine
from stammbaum.services.backup import create_backup


def count_persons(zip_path, tmp_path):
    """Zählt die Personen in der Datenbank innerhalb des ZIPs."""
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract("stammbaum.db", tmp_path / "entpackt")
    connection = sqlite3.connect(tmp_path / "entpackt" / "stammbaum.db")
    try:
        return connection.execute("SELECT COUNT(*) FROM person").fetchone()[0]
    finally:
        connection.close()


def test_create_backup_zips_database_and_photos(client, make_person, settings, tmp_path):
    make_person()
    settings.photo_dir.mkdir()
    (settings.photo_dir / "1-abcdef12.jpg").write_bytes(b"bild")
    engine = make_engine(settings.db_url)
    target = create_backup(
        engine, settings.backup_dir, settings.photo_dir, now=datetime(2026, 11, 9, 14, 30, 5)
    )
    engine.dispose()
    assert target.name == "stammbaum-20261109-143005.zip"
    with zipfile.ZipFile(target) as archive:
        assert sorted(archive.namelist()) == ["photos/1-abcdef12.jpg", "stammbaum.db"]
        assert archive.read("photos/1-abcdef12.jpg") == b"bild"
    assert count_persons(target, tmp_path) == 1
    # Die temporäre Datenbankkopie bleibt nicht liegen.
    assert [p.name for p in settings.backup_dir.iterdir()] == [target.name]


def test_backup_without_photo_dir(client, settings):
    engine = make_engine(settings.db_url)
    target = create_backup(engine, settings.backup_dir, settings.photo_dir)
    engine.dispose()
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["stammbaum.db"]


def test_backup_endpoint_returns_zip(client, make_person, settings, tmp_path):
    make_person()
    response = client.post("/api/backup")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]
    backups = list(settings.backup_dir.glob("stammbaum-*.zip"))
    assert len(backups) == 1
    assert count_persons(backups[0], tmp_path) == 1

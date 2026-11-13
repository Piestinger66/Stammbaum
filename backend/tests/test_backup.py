import sqlite3
import zipfile
from datetime import datetime

import pytest

from stammbaum.db.session import make_engine
from stammbaum.services.backup import create_backup, list_backups


def count_persons(zip_path, tmp_path):
    """Zählt die Personen in der Datenbank innerhalb des ZIPs."""
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract("stammbaum.db", tmp_path / "entpackt")
    connection = sqlite3.connect(tmp_path / "entpackt" / "stammbaum.db")
    try:
        return connection.execute("SELECT COUNT(*) FROM person").fetchone()[0]
    finally:
        connection.close()


def test_create_backup_zips_database_and_photos(client, make_person, tree_paths, tmp_path):
    make_person()
    tree_paths.photo_dir.mkdir()
    (tree_paths.photo_dir / "1-abcdef12.jpg").write_bytes(b"bild")
    engine = make_engine(tree_paths.db_url)
    target = create_backup(
        engine, tree_paths.backup_dir, tree_paths.photo_dir, now=datetime(2026, 11, 9, 14, 30, 5)
    )
    engine.dispose()
    assert target.name == "stammbaum-20261109-143005.zip"
    with zipfile.ZipFile(target) as archive:
        assert sorted(archive.namelist()) == ["photos/1-abcdef12.jpg", "stammbaum.db"]
        assert archive.read("photos/1-abcdef12.jpg") == b"bild"
    assert count_persons(target, tmp_path) == 1
    # Die temporäre Datenbankkopie bleibt nicht liegen.
    assert [p.name for p in tree_paths.backup_dir.iterdir()] == [target.name]


def test_backup_without_photo_dir(client, tree_paths):
    engine = make_engine(tree_paths.db_url)
    target = create_backup(engine, tree_paths.backup_dir, tree_paths.photo_dir)
    engine.dispose()
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["stammbaum.db"]


def test_backup_endpoint_returns_zip(client, make_person, tree_paths, tmp_path):
    make_person()
    response = client.post("/api/backup")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]
    backups = list(tree_paths.backup_dir.glob("stammbaum-*.zip"))
    assert len(backups) == 1
    assert count_persons(backups[0], tmp_path) == 1


STAMP = datetime(2026, 11, 9, 14, 30, 5)


def backup_at(tree_paths, now=STAMP, reason=None):
    engine = make_engine(tree_paths.db_url)
    try:
        return create_backup(
            engine, tree_paths.backup_dir, tree_paths.photo_dir, now=now, reason=reason
        )
    finally:
        engine.dispose()


def test_reason_is_part_of_the_name(client, tree_paths):
    assert backup_at(tree_paths, reason="vor-loeschen").name == (
        "stammbaum-20261109-143005-vor-loeschen.zip"
    )


def test_same_second_does_not_overwrite(client, make_person, tree_paths, tmp_path):
    first = backup_at(tree_paths)
    make_person()
    second = backup_at(tree_paths)
    assert second.name == "stammbaum-20261109-143005-2.zip"
    assert count_persons(first, tmp_path / "a") == 0  # erste Sicherung unverändert
    assert count_persons(second, tmp_path / "b") == 1


def test_invalid_reason_is_rejected(client, tree_paths):
    with pytest.raises(ValueError):
        backup_at(tree_paths, reason="../boese")


def test_list_backups_newest_first_with_details(client, make_person, tree_paths):
    make_person()
    backup_at(tree_paths, now=datetime(2026, 11, 1, 8, 0, 0))
    make_person()
    backup_at(tree_paths, now=datetime(2026, 11, 2, 9, 15, 0), reason="vor-loeschen")
    # Fremde Dateien und alte .db-Sicherungen erscheinen nicht.
    (tree_paths.backup_dir / "notizen.txt").write_text("x")
    (tree_paths.backup_dir / "stammbaum-20261101-080000.db").write_bytes(b"alt")
    (tree_paths.backup_dir / "stammbaum-kaputt.zip").write_bytes(b"x")

    backups = list_backups(tree_paths.backup_dir)

    assert [b.name for b in backups] == [
        "stammbaum-20261102-091500-vor-loeschen.zip",
        "stammbaum-20261101-080000.zip",
    ]
    assert backups[0].created == datetime(2026, 11, 2, 9, 15, 0)
    assert backups[0].reason == "vor-loeschen"
    assert backups[1].reason is None
    assert [b.persons for b in backups] == [2, 1]
    assert backups[0].size == (tree_paths.backup_dir / backups[0].name).stat().st_size


def test_list_marks_damaged_backup(tree_paths):
    tree_paths.backup_dir.mkdir(parents=True)
    (tree_paths.backup_dir / "stammbaum-20261101-080000.zip").write_bytes(b"kein zip")
    [info] = list_backups(tree_paths.backup_dir)
    assert info.persons is None


def test_list_without_backup_dir(tree_paths):
    assert list_backups(tree_paths.backup_dir) == []


def test_list_same_second_newest_first(client, tree_paths):
    backup_at(tree_paths)
    backup_at(tree_paths)
    backup_at(tree_paths)
    assert [b.name for b in list_backups(tree_paths.backup_dir)] == [
        "stammbaum-20261109-143005-3.zip",
        "stammbaum-20261109-143005-2.zip",
        "stammbaum-20261109-143005.zip",
    ]

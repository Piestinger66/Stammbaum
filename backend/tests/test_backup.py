import sqlite3
from datetime import datetime

from stammbaum.db.session import make_engine
from stammbaum.services.backup import create_backup


def count_persons(path):
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT COUNT(*) FROM person").fetchone()[0]
    finally:
        connection.close()


def test_create_backup_copies_data(client, make_person, settings):
    make_person()
    engine = make_engine(settings.db_url)
    target = create_backup(engine, settings.backup_dir, now=datetime(2026, 11, 9, 14, 30, 5))
    engine.dispose()
    assert target.name == "stammbaum-20261109-143005.db"
    assert count_persons(target) == 1


def test_backup_endpoint_returns_file(client, make_person, settings):
    make_person()
    response = client.post("/api/backup")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    backups = list(settings.backup_dir.glob("stammbaum-*.db"))
    assert len(backups) == 1
    assert count_persons(backups[0]) == 1

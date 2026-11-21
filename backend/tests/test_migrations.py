from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Base
from stammbaum.db.session import make_engine


def test_migrations_match_models(tmp_path):
    """Schützt davor, Modelle zu ändern und die Migration zu vergessen."""
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert diff == []


def test_migration_removes_existing_empty_families(tmp_path):
    """Bestand: Familien ohne Partner mit höchstens einem Kind werden aufgeräumt."""
    import sqlite3

    from alembic import command
    from alembic.config import Config

    from stammbaum.db.migrate import BACKEND_DIR

    db = tmp_path / "alt.db"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db.as_posix()}")
    command.upgrade(config, "0131d6111079")  # Stand vor dem Aufräumen

    con = sqlite3.connect(db)
    con.executescript(
        """
        INSERT INTO person (id, given_names, surname, sex) VALUES (1, 'A', '', 'U'),
            (2, 'B', '', 'U'), (3, 'C', '', 'U');
        INSERT INTO family (id, kind) VALUES (1, 'unknown'), (2, 'unknown'), (3, 'unknown');
        INSERT INTO family (id, partner1_id, kind) VALUES (4, 1, 'unknown');
        INSERT INTO family_child (family_id, child_id, relation, position) VALUES
            (1, 1, 'birth', 0),
            (2, 2, 'birth', 0), (2, 3, 'birth', 1),
            (4, 3, 'birth', 0);
        """
    )
    con.commit()
    con.close()

    command.upgrade(config, "head")
    con = sqlite3.connect(db)
    families = [row[0] for row in con.execute("SELECT id FROM family ORDER BY id")]
    children = con.execute("SELECT COUNT(*) FROM family_child WHERE family_id = 1").fetchone()[0]
    con.close()
    # 1 (ein Kind) und 3 (leer) weg; 2 (Geschwister) und 4 (mit Partner) bleiben.
    assert families == [2, 4]
    assert children == 0


def test_existing_persons_are_not_deceased_after_migration(tmp_path):
    """Bestand: Die neue Spalte deceased ist für alte Zeilen 0 (Regel entscheidet weiter)."""
    import sqlite3

    from alembic import command
    from alembic.config import Config

    from stammbaum.db.migrate import BACKEND_DIR

    db = tmp_path / "alt.db"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db.as_posix()}")
    command.upgrade(config, "9b6c5124a572")  # Stand vor dem Feld deceased

    con = sqlite3.connect(db)
    con.execute("INSERT INTO person (id, given_names, surname, sex) VALUES (1, 'A', '', 'U')")
    con.commit()
    con.close()

    command.upgrade(config, "head")
    con = sqlite3.connect(db)
    value = con.execute("SELECT deceased FROM person WHERE id = 1").fetchone()[0]
    con.close()
    assert value == 0

    command.downgrade(config, "9b6c5124a572")  # Rückweg funktioniert ebenfalls


def test_migrations_keep_linked_rows(tmp_path):
    """Regression 2026-11-13: Baut eine Migration eine Tabelle neu auf (SQLite: kopieren,
    alte Tabelle löschen, umbenennen), darf das DROP TABLE keine ON-DELETE-Regeln auslösen.
    Sonst verschwinden Kinder-Zuordnungen und Kartenpositionen, und Partner werden NULL."""
    import sqlite3

    from alembic import command

    from stammbaum.db.migrate import alembic_config

    db = tmp_path / "alt.db"
    config = alembic_config(f"sqlite:///{db.as_posix()}")
    start = "eb29d3e86009"  # erster Stand mit allen heutigen Tabellen
    command.upgrade(config, start)

    con = sqlite3.connect(db)
    con.executescript(
        """
        INSERT INTO person (id, given_names, surname, sex) VALUES (1, 'Vater', '', 'M'),
            (2, 'Mutter', '', 'F'), (3, 'Kind', '', 'U');
        INSERT INTO family (id, partner1_id, partner2_id, kind) VALUES (1, 1, 2, 'marriage');
        INSERT INTO family_child (family_id, child_id, relation, position)
            VALUES (1, 3, 'birth', 0);
        INSERT INTO view (id, name, style, collapse, sort)
            VALUES (1, 'Ganzer Baum', 'classic', '{}', 0);
        INSERT INTO view_position (view_id, person_id, x, y, generation, color)
            VALUES (1, 1, 10, 20, 0, '#aa3300'), (1, 3, 30, 40, 1, NULL);
        INSERT INTO view_text (id, view_id, x, y, text, size, bold, italic, framed, align)
            VALUES (1, 1, 5, 6, 'Hallo', 'medium', 0, 0, 0, 'left');
        """
    )
    con.commit()
    con.close()

    def snapshot():
        con = sqlite3.connect(db)
        try:
            return {
                "family": con.execute("SELECT id, partner1_id, partner2_id FROM family").fetchall(),
                "children": con.execute("SELECT family_id, child_id FROM family_child").fetchall(),
                "positions": con.execute(
                    "SELECT view_id, person_id, x, y, color FROM view_position ORDER BY person_id"
                ).fetchall(),
                "texts": con.execute("SELECT id, view_id, x, y FROM view_text").fetchall(),
            }
        finally:
            con.close()

    before = snapshot()
    assert before["children"] == [(1, 3)]  # Ausgangslage wirklich befüllt

    command.upgrade(config, "head")
    assert snapshot() == before

    command.downgrade(config, start)  # auch der Rückweg baut Tabellen neu auf
    assert snapshot() == before


def test_sources_migration_down_and_up(tmp_path):
    """Plan 18: Quellen-Tabellen lassen sich entfernen und wieder anlegen."""
    import sqlite3

    from alembic import command

    from stammbaum.db.migrate import alembic_config

    db = tmp_path / "q.db"
    config = alembic_config(f"sqlite:///{db.as_posix()}")
    command.upgrade(config, "head")
    command.downgrade(config, "495e7ac3419e")
    tables = {r[0] for r in sqlite3.connect(db).execute("SELECT name FROM sqlite_master")}
    assert "source" not in tables and "citation" not in tables
    command.upgrade(config, "head")
    tables = {r[0] for r in sqlite3.connect(db).execute("SELECT name FROM sqlite_master")}
    assert {"source", "citation", "citation_image"} <= tables

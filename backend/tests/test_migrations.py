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

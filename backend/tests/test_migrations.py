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

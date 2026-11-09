"""Alembic-Umgebung. URL: aus der Alembic-Config (Tests/App) oder aus stammbaum.config."""

from logging.config import fileConfig

from alembic import context

from stammbaum.config import load_settings
from stammbaum.db.models import Base
from stammbaum.db.session import make_engine

config = context.config
if config.config_file_name is not None:
    # disable_existing_loggers=False: sonst schaltet Alembic die Logger von App/pytest ab.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    settings = load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings.db_url


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(_database_url())
    with engine.connect() as connection:
        # render_as_batch: SQLite kann Spalten nur per Tabellen-Neuaufbau ändern.
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

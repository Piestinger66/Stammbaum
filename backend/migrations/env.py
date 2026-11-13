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
    # Ohne URL (alembic-Befehl von Hand): der zuletzt geöffnete Stammbaum (Plan 10).
    from stammbaum.trees import current_tree_paths

    return current_tree_paths(load_settings()).db_url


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
        # Fremdschlüssel während der Migration AUS: Ein Tabellen-Neuaufbau (batch) löscht die
        # alte Tabelle per DROP TABLE – bei eingeschalteten Fremdschlüsseln löst das die
        # ON-DELETE-Regeln aus (Kinder, Positionen weg; Partner NULL). Regression 2026-11-13.
        # Das PRAGMA wirkt nur außerhalb einer Transaktion, daher vor begin_transaction.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        # render_as_batch: SQLite kann Spalten nur per Tabellen-Neuaufbau ändern.
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
            # Ohne Fremdschlüssel prüft niemand die Verweise – also hier, bevor bestätigt wird.
            broken = connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
            if broken:
                raise RuntimeError(f"Migration hinterlässt ungültige Verweise: {broken[:5]}")
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

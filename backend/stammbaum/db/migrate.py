"""Datenbank programmatisch auf den neuesten Stand bringen."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

BACKEND_DIR = Path(__file__).resolve().parents[2]


def alembic_config(db_url: str | None = None) -> Config:
    """Alembic-Konfiguration mit absoluten Pfaden – unabhängig vom Arbeitsverzeichnis."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if db_url is not None:
        config.set_main_option("sqlalchemy.url", db_url)
    return config


def upgrade_to_head(db_url: str) -> None:
    command.upgrade(alembic_config(db_url), "head")


def known_revisions() -> set[str]:
    """Alle Schema-Versionen, die dieses Programm kennt. Eine Datenbank mit einer anderen
    Version stammt aus einer neueren Programmversion."""
    script = ScriptDirectory.from_config(alembic_config())
    return {revision.revision for revision in script.walk_revisions()}

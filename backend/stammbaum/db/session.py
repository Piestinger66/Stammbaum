"""Engine-Erzeugung für SQLite."""

from sqlalchemy import Engine, create_engine, event


def make_engine(url: str) -> Engine:
    engine = create_engine(url)

    # SQLite prüft Fremdschlüssel (inkl. ON DELETE) nur, wenn es pro Verbindung
    # ausdrücklich eingeschaltet wird.
    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine

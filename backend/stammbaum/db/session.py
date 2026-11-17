"""Engine-Erzeugung für SQLite."""

from sqlalchemy import Engine, create_engine, event


def make_engine(url: str) -> Engine:
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def _configure(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        # SQLite prüft Fremdschlüssel (inkl. ON DELETE) nur, wenn es pro Verbindung
        # ausdrücklich eingeschaltet wird.
        cursor.execute("PRAGMA foreign_keys=ON")
        # Schema-Code (Trigger, Views, Defaults) darf keine Funktionen aufrufen, die nicht als
        # harmlos markiert sind – etwa SQLAlchemys Python-regexp(). Wichtig für Datenbanken aus
        # fremden Sicherungen, die beim Wiederherstellen migriert werden (Security F6).
        cursor.execute("PRAGMA trusted_schema=OFF")
        cursor.close()

    return engine

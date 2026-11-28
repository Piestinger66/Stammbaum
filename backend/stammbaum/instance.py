"""Schutz gegen doppelten Start – höchstens ein Programm je Datenordner.

Zwei Instanzen auf derselben Datenbank würden die Änderungen der jeweils anderen nicht
sehen und sich gegenseitig überschreiben (z. B. Kartenpositionen). Deshalb hält jede
laufende Instanz eine Betriebssystem-Sperre auf data/stammbaum.lock.

Warum eine Sperre und keine bloße „läuft“-Datei: Das Betriebssystem gibt die Sperre beim
Prozessende immer frei – auch nach einem Absturz. Es bleiben also keine verwaisten
Sperren zurück, die einen Neustart verhindern.
"""

import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO

LOCK_NAME = "stammbaum.lock"
# Prozessnummer der laufenden Instanz – damit ein zweiter Start deren Fenster nach vorne
# holen kann. Eigene Datei, weil Windows den gesperrten Bereich der Sperrdatei nicht lesen lässt.
PID_NAME = "stammbaum.pid"
ALREADY_RUNNING_MESSAGE = (
    "Ahnengrün ist bereits geöffnet (siehe Taskleiste).\n"
    "Das Programm kann immer nur einmal gleichzeitig laufen."
)


class AlreadyRunning(Exception):
    """Für diesen Datenordner läuft bereits Ahnengrün."""


def _lock(handle: IO) -> None:
    """Sperrt ohne Warten; OSError, wenn schon gesperrt."""
    if sys.platform == "win32":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(handle: IO) -> None:
    if sys.platform == "win32":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def single_instance(data_dir: Path) -> Iterator[None]:
    """Hält die Sperre für die Dauer des with-Blocks; AlreadyRunning, wenn vergeben."""
    data_dir.mkdir(parents=True, exist_ok=True)
    handle = open(data_dir / LOCK_NAME, "a+")  # "a+" legt an, ohne Inhalt zu löschen
    try:
        _lock(handle)
    except OSError as exc:
        handle.close()
        raise AlreadyRunning from exc
    pid_file = data_dir / PID_NAME
    try:
        pid_file.write_text(str(os.getpid()), encoding="ascii")
        yield
    finally:
        pid_file.unlink(missing_ok=True)
        _unlock(handle)
        handle.close()


def running_pid(data_dir: Path) -> int | None:
    """Prozessnummer der laufenden Instanz; None, wenn unbekannt (Start läuft gerade an)."""
    try:
        return int((data_dir / PID_NAME).read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None

"""Einmal-Kennungen für Dateien, die im nativen Öffnen-Dialog gewählt wurden (Plan 14).

Damit der GEDCOM-Import Fotos neben einer losen `.ged` findet, muss der Server wissen, wo die
Datei liegt. Den Pfad bekommt die Oberfläche aber nie zu sehen – sonst könnte ein Aufrufer jeden
beliebigen Pfad schicken und der Server würde ihn lesen. Stattdessen merkt sich der Server den
Pfad aus dem Dialog unter einer zufälligen Kennung; die Oberfläche reicht nur diese weiter.

Kennungen sind einmal nutzbar, laufen nach `ttl` Sekunden ab und liegen nur im Speicher.
Mehr als `max_entries` gibt es nicht – die ältesten fallen heraus (in der Praxis gibt es eine).
"""

import secrets
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path


class PickStore:
    def __init__(
        self,
        ttl: float = 600,
        max_entries: int = 8,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ttl = ttl
        self._max_entries = max_entries
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: OrderedDict[str, tuple[Path, float]] = OrderedDict()

    def put(self, path: Path) -> str:
        token = secrets.token_urlsafe(16)
        with self._lock:
            self._entries[token] = (path, self._clock() + self._ttl)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
        return token

    def take(self, token: str) -> Path | None:
        """Pfad zur Kennung – und die Kennung ist danach verbraucht. None: unbekannt/abgelaufen."""
        with self._lock:
            entry = self._entries.pop(token, None)
        if entry is None:
            return None
        path, expires = entry
        return path if self._clock() <= expires else None

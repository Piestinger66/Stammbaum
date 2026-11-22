"""Orte (Plan 19): finden oder anlegen über den Namen."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Place, place_key


class PlaceResolver:
    """Ortsname → Ort; legt fehlende Orte an.

    Lädt alle Orte einmal in ein Wörterbuch – so bleibt auch ein großer GEDCOM-Import linear
    (keine Abfrage je Person). Neue Orte landen in der Sitzung und im Wörterbuch; gespeichert
    wird mit dem nächsten Commit des Aufrufers.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._by_key = {place.name_key: place for place in session.scalars(select(Place))}

    def resolve(self, text: str | None) -> Place | None:
        """Leerer Text → kein Ort. Schreibweise eines vorhandenen Orts bleibt unverändert."""
        name = " ".join((text or "").split())
        if not name:
            return None
        key = place_key(name)
        place = self._by_key.get(key)
        if place is None:
            place = Place(name=name, name_key=key)
            self._session.add(place)
            self._by_key[key] = place
        return place


def resolve_place(session: Session, text: str | None) -> Place | None:
    """Einzelner Ort – für Formulare. Für viele Orte PlaceResolver nehmen."""
    name = " ".join((text or "").split())
    if not name:
        return None
    key = place_key(name)
    place = session.scalar(select(Place).where(Place.name_key == key))
    if place is None:
        place = Place(name=name, name_key=key)
        session.add(place)
    return place

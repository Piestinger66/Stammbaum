"""Orte (Plan 19): finden oder anlegen über den Namen, Ortsverzeichnis verwalten."""

from collections import Counter

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from stammbaum.db.models import Family, Person, Place, place_key
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import PlaceIn
from stammbaum.services.sources import family_name
from stammbaum.services.warnings import display_name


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


# --- Ortsverzeichnis (Tranche B) --------------------------------------------------------

# (Spalte, Angabe) – wo ein Ort verwendet werden kann
_PERSON_USES = ((Person.birth_place_id, "birth"), (Person.death_place_id, "death"))


def list_places(session: Session) -> list[Place]:
    """Nach Name sortiert (ohne Groß-/Kleinschreibung, Umlaute wie geschrieben)."""
    return sorted(session.scalars(select(Place)), key=lambda p: (p.name_key, p.id))


def get_place(session: Session, place_id: int) -> Place:
    place = session.get(Place, place_id)
    if place is None:
        raise NotFoundError("Ort", place_id)
    return place


def _check_name_free(session: Session, key: str, own_id: int | None) -> None:
    other = session.scalar(select(Place).where(Place.name_key == key))
    if other is not None and other.id != own_id:
        raise DomainError("place_exists", f"Den Ort „{other.name}“ gibt es schon.")


def _apply(place: Place, data: PlaceIn) -> None:
    place.name, place.name_key = data.name, place_key(data.name)
    place.parish, place.note = data.parish, data.note
    place.latitude, place.longitude = data.latitude, data.longitude


def create_place(session: Session, data: PlaceIn) -> Place:
    _check_name_free(session, place_key(data.name), None)
    place = Place()
    _apply(place, data)
    session.add(place)
    session.commit()
    return place


def update_place(session: Session, place_id: int, data: PlaceIn) -> Place:
    """Umbenennen wirkt überall, wo der Ort verwendet wird."""
    place = get_place(session, place_id)
    _check_name_free(session, place_key(data.name), place.id)
    _apply(place, data)
    session.commit()
    return place


def use_counts(session: Session) -> dict[int, int]:
    """Ort → Anzahl Verwendungen (Geburt, Tod, Heirat zusammen)."""
    counts: Counter[int] = Counter()
    for column in (Person.birth_place_id, Person.death_place_id, Family.marriage_place_id):
        rows = session.execute(
            select(column, func.count()).where(column.is_not(None)).group_by(column)
        )
        counts.update({place_id: count for place_id, count in rows})
    return dict(counts)


def delete_place(session: Session, place_id: int) -> None:
    place = get_place(session, place_id)
    count = use_counts(session).get(place_id, 0)
    if count:
        raise DomainError(
            "place_in_use",
            f"Der Ort wird noch bei {count} Angabe(n) verwendet und kann nicht gelöscht werden.",
        )
    session.delete(place)
    session.commit()


def place_uses(session: Session, place_id: int) -> list[dict]:
    """Wo der Ort vorkommt – Personen nach Id, dann Familien."""
    get_place(session, place_id)
    uses = []
    persons = session.scalars(
        select(Person)
        .where(or_(Person.birth_place_id == place_id, Person.death_place_id == place_id))
        .order_by(Person.id)
    )
    for person in persons:
        for column, fact in _PERSON_USES:
            if getattr(person, column.key) == place_id:
                uses.append(
                    {"person_id": person.id, "family_id": None, "fact": fact,
                     "owner_name": display_name(person)}
                )  # fmt: skip
    families = session.scalars(
        select(Family).where(Family.marriage_place_id == place_id).order_by(Family.id)
    )
    for family in families:
        uses.append(
            {"person_id": None, "family_id": family.id, "fact": "marriage",
             "owner_name": family_name(session, family)}
        )  # fmt: skip
    return uses


def merge_places(session: Session, place_id: int, into_id: int) -> Place:
    """Hängt alle Verwendungen von `place_id` auf `into_id` um und löscht `place_id`.

    Kirchengemeinde, Koordinaten und Notiz werden übernommen, wo der Zielort keine hat; Name
    und vorhandene Angaben des Ziels bleiben. Alles in einer Transaktion.
    """
    if place_id == into_id:
        raise DomainError(
            "merge_self", "Ein Ort kann nicht mit sich selbst zusammengeführt werden."
        )
    source = get_place(session, place_id)
    target = get_place(session, into_id)
    for column in (Person.birth_place_id, Person.death_place_id):
        session.execute(update(Person).where(column == place_id).values({column: into_id}))
    session.execute(
        update(Family).where(Family.marriage_place_id == place_id).values(marriage_place_id=into_id)
    )
    target.parish = target.parish or source.parish
    target.note = target.note or source.note
    if target.latitude is None:
        target.latitude, target.longitude = source.latitude, source.longitude
    session.delete(source)
    session.commit()
    session.expire_all()  # geladene Personen/Familien zeigen sonst noch den alten Ort
    return target

"""Anlegen, Lesen, Ändern und Löschen von Personen."""

from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Person
from stammbaum.errors import NotFoundError
from stammbaum.schemas import PersonIn
from stammbaum.services.families import remove_empty_families
from stammbaum.services.photos import remove_photo_files
from stammbaum.services.places import resolve_place
from stammbaum.services.scans import remove_orphan_scans

_PLACE_FIELDS = ("birth_place", "death_place")


def _fields(data: PersonIn) -> dict[str, Any]:
    # Bewusst kein model_dump(): FuzzyDate soll als Objekt erhalten bleiben, nicht als dict.
    return {
        name: getattr(data, name) for name in PersonIn.model_fields if name not in _PLACE_FIELDS
    }


def _apply_places(session: Session, person: Person, data: PersonIn) -> None:
    """Ortsnamen → Orte (Plan 19); ein neuer Name legt einen Ort an."""
    person.birth_place_ref = resolve_place(session, data.birth_place)
    person.death_place_ref = resolve_place(session, data.death_place)


def list_persons(session: Session) -> list[Person]:
    return list(session.scalars(select(Person).order_by(Person.id)))


def get_person(session: Session, person_id: int) -> Person:
    person = session.get(Person, person_id)
    if person is None:
        raise NotFoundError("Person", person_id)
    return person


def create_person(session: Session, data: PersonIn) -> Person:
    person = Person(**_fields(data))
    _apply_places(session, person, data)
    session.add(person)
    session.commit()
    return person


def update_person(session: Session, person_id: int, data: PersonIn) -> Person:
    person = get_person(session, person_id)
    for name, value in _fields(data).items():
        setattr(person, name, value)
    _apply_places(session, person, data)
    session.commit()
    return person


def delete_person(session: Session, person_id: int, photo_dir: Path | None = None) -> None:
    """Löscht die Person. Die Datenbank entfernt sie aus Familien (ON DELETE); Familien, die
    danach ohne Partner und mit höchstens einem Kind dastehen, werden mitgelöscht.

    Mit photo_dir werden auch die Fotodateien entfernt – erst nach dem Commit, damit bei
    einem Datenbankfehler kein Foto verloren geht.
    """
    delete_persons(session, [person_id], photo_dir)


def check_persons_exist(session: Session, person_ids: list[int]) -> list[Person]:
    """Alle Personen laden – NotFoundError bei der ersten unbekannten ID."""
    return [get_person(session, person_id) for person_id in person_ids]


def delete_persons(session: Session, person_ids: list[int], photo_dir: Path | None = None) -> None:
    """Löscht mehrere Personen in einer Transaktion (ganz oder gar nicht), sonst wie
    delete_person; leere Familien werden einmal am Ende aufgeräumt."""
    persons = check_persons_exist(session, person_ids)
    for person in persons:
        session.delete(person)
    session.flush()
    remove_empty_families(session)
    session.commit()
    if photo_dir is not None:
        for person in persons:
            remove_photo_files(person, photo_dir)
        remove_orphan_scans(session, photo_dir)  # Belege der Personen (Plan 18)

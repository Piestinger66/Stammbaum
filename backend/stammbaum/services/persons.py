"""Anlegen, Lesen, Ändern und Löschen von Personen."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Person
from stammbaum.errors import NotFoundError
from stammbaum.schemas import PersonIn


def _fields(data: PersonIn) -> dict[str, Any]:
    # Bewusst kein model_dump(): FuzzyDate soll als Objekt erhalten bleiben, nicht als dict.
    return {name: getattr(data, name) for name in PersonIn.model_fields}


def list_persons(session: Session) -> list[Person]:
    return list(session.scalars(select(Person).order_by(Person.id)))


def get_person(session: Session, person_id: int) -> Person:
    person = session.get(Person, person_id)
    if person is None:
        raise NotFoundError("Person", person_id)
    return person


def create_person(session: Session, data: PersonIn) -> Person:
    person = Person(**_fields(data))
    session.add(person)
    session.commit()
    return person


def update_person(session: Session, person_id: int, data: PersonIn) -> Person:
    person = get_person(session, person_id)
    for name, value in _fields(data).items():
        setattr(person, name, value)
    session.commit()
    return person


def delete_person(session: Session, person_id: int) -> None:
    """Löscht die Person. Die Datenbank entfernt sie aus Familien (ON DELETE)."""
    session.delete(get_person(session, person_id))
    session.commit()

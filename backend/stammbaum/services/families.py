"""Familien verwalten – inkl. Prüfung auf unmögliche Verwandtschaften."""

from collections.abc import Callable
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.rules import would_create_cycle
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import FamilyIn
from stammbaum.services.places import resolve_place
from stammbaum.services.warnings import display_name

_SCALAR_FIELDS = (
    "partner1_id",
    "partner2_id",
    "kind",
    "marriage_date",
    "end_date",
)


def parents_lookup(session: Session) -> Callable[[int], list[int]]:
    """Liefert eine Funktion: Person-ID → IDs ihrer Eltern (über alle Familien)."""

    def parents_of(person_id: int) -> list[int]:
        rows = session.execute(
            select(Family.partner1_id, Family.partner2_id)
            .join(FamilyChild, FamilyChild.family_id == Family.id)
            .where(FamilyChild.child_id == person_id)
        )
        return [pid for row in rows for pid in row if pid is not None]

    return parents_of


def _validate(session: Session, data: FamilyIn) -> None:
    """Harte Prüfungen vor dem Speichern. Wirft DomainError."""
    partner_ids = [pid for pid in (data.partner1_id, data.partner2_id) if pid is not None]
    for person_id in partner_ids + [link.child_id for link in data.children]:
        if session.get(Person, person_id) is None:
            raise DomainError("unknown_person", f"Person {person_id} existiert nicht.")

    parents_of = parents_lookup(session)
    for link in data.children:
        if would_create_cycle(link.child_id, partner_ids, parents_of):
            child = session.get(Person, link.child_id)
            raise DomainError(
                "cycle", f"Unmöglich: {display_name(child)} wäre damit Vorfahre von sich selbst."
            )


def _apply(session: Session, family: Family, data: FamilyIn) -> None:
    values: dict[str, Any] = {name: getattr(data, name) for name in _SCALAR_FIELDS}
    for name, value in values.items():
        setattr(family, name, value)
    family.marriage_place_ref = resolve_place(session, data.marriage_place)
    family.children = [
        FamilyChild(child_id=link.child_id, relation=link.relation, position=index)
        for index, link in enumerate(data.children)
    ]


def list_families(session: Session) -> list[Family]:
    return list(session.scalars(select(Family).order_by(Family.id)))


def get_family(session: Session, family_id: int) -> Family:
    family = session.get(Family, family_id)
    if family is None:
        raise NotFoundError("Familie", family_id)
    return family


def create_family(session: Session, data: FamilyIn) -> Family:
    _validate(session, data)
    family = Family()
    _apply(session, family, data)
    session.add(family)
    session.commit()
    return family


def update_family(session: Session, family_id: int, data: FamilyIn) -> Family:
    family = get_family(session, family_id)
    _validate(session, data)
    # Alte Kind-Zeilen zuerst löschen: sonst kann SQLAlchemy die neuen Zeilen vor dem
    # Löschen der alten einfügen → Primärschlüssel-Konflikt bei unverändertem Kind.
    family.children.clear()
    session.flush()
    _apply(session, family, data)
    session.commit()
    return family


def delete_family(session: Session, family_id: int) -> None:
    session.delete(get_family(session, family_id))
    session.commit()


# Gleiche Regel als SQL in der Datenmigration …_empty_families.py (Bestand aufräumen).
def remove_empty_families(session: Session) -> None:
    """Entfernt Familien ohne Partner mit höchstens einem Kind – sie sagen nichts mehr aus.

    Entstehen, wenn der einzige Elternteil gelöscht wird. Mit zwei oder mehr Kindern bleibt
    die Familie: Sie hält fest, dass die Kinder Geschwister sind (Eltern unbekannt).
    """
    child_count = (
        select(func.count())
        .select_from(FamilyChild)
        .where(FamilyChild.family_id == Family.id)
        .scalar_subquery()
    )
    empty = select(Family.id).where(
        Family.partner1_id.is_(None), Family.partner2_id.is_(None), child_count <= 1
    )
    session.execute(delete(Family).where(Family.id.in_(empty)))

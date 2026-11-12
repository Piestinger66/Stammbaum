"""Ermittelt Plausibilitätswarnungen für Personen und Familien."""

from collections.abc import Iterator

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.rules import PlausibilityWarning, check_life_dates, check_parent_child


def display_name(person: Person) -> str:
    name = f"{person.given_names or ''} {person.surname or ''}".strip()
    return name or "Unbenannt"  # wie L.unnamed im Frontend


def _parent_child_pairs(session: Session, family: Family) -> Iterator[tuple[Person, Person]]:
    partners = [
        session.get(Person, pid)
        for pid in (family.partner1_id, family.partner2_id)
        if pid is not None
    ]
    for link in family.children:
        child = session.get(Person, link.child_id)
        for parent in partners:
            if parent is not None and child is not None:
                yield parent, child


def _pair_warnings(parent: Person, child: Person) -> list[PlausibilityWarning]:
    return check_parent_child(
        parent.birth_date, child.birth_date, display_name(parent), display_name(child)
    )


def family_warnings(session: Session, family: Family) -> list[PlausibilityWarning]:
    warnings: list[PlausibilityWarning] = []
    for parent, child in _parent_child_pairs(session, family):
        warnings += _pair_warnings(parent, child)
    return warnings


def person_warnings(session: Session, person: Person) -> list[PlausibilityWarning]:
    warnings = check_life_dates(person.birth_date, person.death_date)
    families = session.scalars(
        select(Family).where(
            or_(
                Family.partner1_id == person.id,
                Family.partner2_id == person.id,
                Family.children.any(FamilyChild.child_id == person.id),
            )
        )
    )
    for family in families:
        for parent, child in _parent_child_pairs(session, family):
            if person.id in (parent.id, child.id):
                warnings += _pair_warnings(parent, child)
    return warnings

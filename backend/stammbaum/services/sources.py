"""Quellen und Belege verwalten (Plan 18)."""

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from stammbaum.db.models import Citation, Family, Person, Source
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import CitationIn, SourceIn
from stammbaum.services.warnings import display_name

_SOURCE_FIELDS = ("title", "author", "repository", "call_number", "url", "note")


# --- Quellen ---------------------------------------------------------------------------


def list_sources(session: Session) -> list[Source]:
    return list(session.scalars(select(Source).order_by(func.lower(Source.title), Source.id)))


def get_source(session: Session, source_id: int) -> Source:
    source = session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Quelle", source_id)
    return source


def _apply_source(source: Source, data: SourceIn) -> None:
    for name in _SOURCE_FIELDS:
        setattr(source, name, getattr(data, name))


def create_source(session: Session, data: SourceIn) -> Source:
    source = Source()
    _apply_source(source, data)
    session.add(source)
    session.commit()
    return source


def update_source(session: Session, source_id: int, data: SourceIn) -> Source:
    source = get_source(session, source_id)
    _apply_source(source, data)
    session.commit()
    return source


def use_counts(session: Session) -> dict[int, int]:
    """Quelle → Anzahl Belege."""
    rows = session.execute(select(Citation.source_id, func.count()).group_by(Citation.source_id))
    return {source_id: count for source_id, count in rows}


def delete_source(session: Session, source_id: int) -> None:
    source = get_source(session, source_id)
    count = use_counts(session).get(source_id, 0)
    if count:
        raise DomainError(
            "source_in_use",
            f"Die Quelle wird noch bei {count} Angabe(n) verwendet und kann nicht gelöscht werden.",
        )
    session.delete(source)
    session.commit()


def family_name(session: Session, family: Family) -> str:
    partners = [session.get(Person, pid) for pid in (family.partner1_id, family.partner2_id) if pid]
    return " & ".join(display_name(p) for p in partners if p) or "Familie ohne Partner"


def source_uses(session: Session, source_id: int) -> list[dict]:
    get_source(session, source_id)
    citations = session.scalars(
        select(Citation).where(Citation.source_id == source_id).order_by(Citation.id)
    )
    uses = []
    for c in citations:
        if c.person_id is not None:
            owner = display_name(session.get(Person, c.person_id))
        else:
            owner = family_name(session, session.get(Family, c.family_id))
        uses.append(
            {
                "citation_id": c.id,
                "person_id": c.person_id,
                "family_id": c.family_id,
                "fact": c.fact,
                "page": c.page,
                "owner_name": owner,
            }
        )
    return uses


# --- Belege ----------------------------------------------------------------------------


def _check_refs(session: Session, data: CitationIn) -> None:
    if session.get(Source, data.source_id) is None:
        raise DomainError("unknown_source", f"Quelle {data.source_id} existiert nicht.")
    if data.person_id is not None and session.get(Person, data.person_id) is None:
        raise DomainError("unknown_person", f"Person {data.person_id} existiert nicht.")
    if data.family_id is not None and session.get(Family, data.family_id) is None:
        raise DomainError("unknown_family", f"Familie {data.family_id} existiert nicht.")


def get_citation(session: Session, citation_id: int) -> Citation:
    citation = session.get(Citation, citation_id)
    if citation is None:
        raise NotFoundError("Beleg", citation_id)
    return citation


def _apply_citation(citation: Citation, data: CitationIn) -> None:
    for name in ("source_id", "person_id", "family_id", "fact", "page", "note"):
        setattr(citation, name, getattr(data, name))


def create_citation(session: Session, data: CitationIn) -> Citation:
    _check_refs(session, data)
    owner = (
        Citation.person_id == data.person_id
        if data.person_id is not None
        else Citation.family_id == data.family_id
    )
    last = session.scalar(select(func.max(Citation.position)).where(owner))
    citation = Citation(position=(last or 0) + 1)
    _apply_citation(citation, data)
    session.add(citation)
    session.commit()
    return citation


def update_citation(session: Session, citation_id: int, data: CitationIn) -> Citation:
    citation = get_citation(session, citation_id)
    _check_refs(session, data)
    _apply_citation(citation, data)
    session.commit()
    return citation


def delete_citation(session: Session, citation_id: int) -> None:
    session.delete(get_citation(session, citation_id))
    session.commit()


def citations_of(session: Session, *, person_id: int | None = None, family_id: int | None = None):
    if person_id is not None:
        if session.get(Person, person_id) is None:
            raise NotFoundError("Person", person_id)
        where = Citation.person_id == person_id
    else:
        if session.get(Family, family_id) is None:
            raise NotFoundError("Familie", family_id)
        where = Citation.family_id == family_id
    return list(session.scalars(select(Citation).where(where).order_by(Citation.position)))


CountMap = dict[int, dict[str, int]]


def citation_counts(session: Session) -> tuple[CountMap, CountMap]:
    """Anzahl Belege je Angabe – (Personen, Familien), in einer Abfrage für den ganzen Baum."""
    persons: CountMap = defaultdict(dict)
    families: CountMap = defaultdict(dict)
    rows = session.execute(
        select(Citation.person_id, Citation.family_id, Citation.fact, func.count()).group_by(
            Citation.person_id, Citation.family_id, Citation.fact
        )
    )
    for person_id, family_id, fact, count in rows:
        target = persons[person_id] if person_id is not None else families[family_id]
        target[fact] = count
    return persons, families


def counts_for(
    session: Session, *, person_id: int | None = None, family_id: int | None = None
) -> dict[str, int]:
    """Anzahl Belege je Angabe für eine einzelne Person bzw. Familie."""
    where = (
        Citation.person_id == person_id
        if person_id is not None
        else (Citation.family_id == family_id)
    )
    rows = session.execute(select(Citation.fact, func.count()).where(where).group_by(Citation.fact))
    return {fact: count for fact, count in rows}


def all_citations(session: Session) -> list[Citation]:
    """Alle Belege mit Quelle und Scans – für den GEDCOM-Export."""
    return list(
        session.scalars(
            select(Citation)
            .options(selectinload(Citation.images), selectinload(Citation.source))
            .order_by(Citation.position, Citation.id)
        )
    )

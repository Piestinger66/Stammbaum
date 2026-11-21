"""Quellen und Belege (Plan 18)."""

from fastapi import APIRouter
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Citation, Source
from stammbaum.schemas import CitationIn, CitationOut, SourceIn, SourceOut, SourceUse
from stammbaum.services import sources as service

router = APIRouter(tags=["Quellen"])


def to_source_out(source: Source, uses: int) -> SourceOut:
    return SourceOut.model_validate(source).model_copy(update={"uses": uses})


def to_citation_out(citation: Citation) -> CitationOut:
    return CitationOut.model_validate(citation).model_copy(
        update={"source_title": citation.source.title, "images": []}
    )


def _one_source(session: Session, source: Source) -> SourceOut:
    return to_source_out(source, service.use_counts(session).get(source.id, 0))


@router.get("/api/sources")
def list_sources(session: SessionDep) -> list[SourceOut]:
    counts = service.use_counts(session)
    return [to_source_out(s, counts.get(s.id, 0)) for s in service.list_sources(session)]


@router.post("/api/sources", status_code=201)
def create_source(data: SourceIn, session: SessionDep) -> SourceOut:
    return _one_source(session, service.create_source(session, data))


@router.get("/api/sources/{source_id}")
def get_source(source_id: int, session: SessionDep) -> SourceOut:
    return _one_source(session, service.get_source(session, source_id))


@router.put("/api/sources/{source_id}")
def update_source(source_id: int, data: SourceIn, session: SessionDep) -> SourceOut:
    return _one_source(session, service.update_source(session, source_id, data))


@router.delete("/api/sources/{source_id}", status_code=204)
def delete_source(source_id: int, session: SessionDep) -> None:
    service.delete_source(session, source_id)


@router.get("/api/sources/{source_id}/uses")
def source_uses(source_id: int, session: SessionDep) -> list[SourceUse]:
    return [SourceUse(**u) for u in service.source_uses(session, source_id)]


@router.get("/api/persons/{person_id}/citations")
def person_citations(person_id: int, session: SessionDep) -> list[CitationOut]:
    return [to_citation_out(c) for c in service.citations_of(session, person_id=person_id)]


@router.get("/api/families/{family_id}/citations")
def family_citations(family_id: int, session: SessionDep) -> list[CitationOut]:
    return [to_citation_out(c) for c in service.citations_of(session, family_id=family_id)]


@router.post("/api/citations", status_code=201)
def create_citation(data: CitationIn, session: SessionDep) -> CitationOut:
    return to_citation_out(service.create_citation(session, data))


@router.put("/api/citations/{citation_id}")
def update_citation(citation_id: int, data: CitationIn, session: SessionDep) -> CitationOut:
    return to_citation_out(service.update_citation(session, citation_id, data))


@router.delete("/api/citations/{citation_id}", status_code=204)
def delete_citation(citation_id: int, session: SessionDep) -> None:
    service.delete_citation(session, citation_id)

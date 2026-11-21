"""Quellen und Belege (Plan 18)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.api.photos import photo_body
from stammbaum.db.models import Citation, Source
from stammbaum.errors import NotFoundError
from stammbaum.schemas import (
    CitationImageOut,
    CitationIn,
    CitationOut,
    SourceIn,
    SourceOut,
    SourceUse,
)
from stammbaum.services import scans
from stammbaum.services import sources as service
from stammbaum.services.photos import PhotoSize

router = APIRouter(tags=["Quellen"])


def to_source_out(source: Source, uses: int) -> SourceOut:
    return SourceOut.model_validate(source).model_copy(update={"uses": uses})


def to_citation_out(citation: Citation) -> CitationOut:
    images = []
    for image in citation.images:
        url, thumb_url = scans.scan_urls(image)
        images.append(CitationImageOut(id=image.id, url=url, thumb_url=thumb_url))
    # Nicht model_validate(citation): das ORM-Feld `images` hat eine andere Form als die Ausgabe.
    fields = ("id", "source_id", "person_id", "family_id", "fact", "page", "note")
    return CitationOut(
        **{name: getattr(citation, name) for name in fields},
        source_title=citation.source.title,
        images=images,
    )


def _photo_dir(request: Request):
    return get_workspace(request).paths.photo_dir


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


@router.get("/api/citations/{citation_id}")
def get_citation(citation_id: int, session: SessionDep) -> CitationOut:
    return to_citation_out(service.get_citation(session, citation_id))


@router.put("/api/citations/{citation_id}")
def update_citation(citation_id: int, data: CitationIn, session: SessionDep) -> CitationOut:
    return to_citation_out(service.update_citation(session, citation_id, data))


@router.delete("/api/citations/{citation_id}", status_code=204)
def delete_citation(citation_id: int, request: Request, session: SessionDep) -> None:
    service.delete_citation(session, citation_id)
    scans.remove_orphan_scans(session, _photo_dir(request))


# --- Scans (Tranche B) -----------------------------------------------------------------


@router.post("/api/citations/{citation_id}/scans")
def add_scan(
    citation_id: int,
    request: Request,
    data: Annotated[bytes, Depends(photo_body)],
    session: SessionDep,
) -> CitationOut:
    """Scan als roher Request-Body (wie das Personenfoto), höchstens 20 MB."""
    citation = service.get_citation(session, citation_id)
    scans.add_scan(session, citation, data, _photo_dir(request))
    return to_citation_out(citation)


@router.delete("/api/citations/{citation_id}/scans/{scan_id}")
def delete_scan(
    citation_id: int, scan_id: int, request: Request, session: SessionDep
) -> CitationOut:
    citation = service.get_citation(session, citation_id)
    scans.delete_scan(session, citation, scan_id, _photo_dir(request))
    return to_citation_out(citation)


@router.get("/api/scans/{scan_id}")
def get_scan(
    scan_id: int, request: Request, session: SessionDep, size: PhotoSize = "full"
) -> FileResponse:
    path = scans.scan_file(scans.get_scan(session, scan_id), _photo_dir(request), size)
    if path is None or not path.is_file():
        raise NotFoundError("Scan", scan_id)
    return FileResponse(
        path, media_type=scans.media_type(path), headers={"X-Content-Type-Options": "nosniff"}
    )

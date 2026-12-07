"""PDF-Berichte (Plan 22): Personenblatt, Ahnenliste, Nachkommenliste.

Im Browser als Download (GET), im Programmfenster über den nativen Speichern-Dialog (POST …/save).
Sicherheit: Der Zielpfad kommt nur aus dem Dialog; die Anfragemodelle lehnen zusätzliche Felder
ab (extra="forbid"), damit ein mitgeschickter Pfad nicht still übergangen wird. Generationen sind
auf 1–99 begrenzt. Wie alle /api-Endpunkte hinter Sitzung, Origin-Prüfung und Pflicht-Header.
"""

import unicodedata
from datetime import date
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.api.files import SaveDialog
from stammbaum.domain.living import is_living
from stammbaum.errors import NotFoundError
from stammbaum.services.persons import get_person
from stammbaum.services.reports.content import (
    MAX_GENERATIONS,
    Report,
    ReportOptions,
    ancestors,
    descendants,
    person_sheet,
)
from stammbaum.services.reports.index import TreeIndex
from stammbaum.services.reports.pdf import RenderedPdf, render_pdf

router = APIRouter(prefix="/api/reports", tags=["Berichte"])

ReportKind = Literal["person", "ancestors", "descendants"]
PAGES_HEADER = "X-Stammbaum-Seiten"
BUILDERS = {"person": person_sheet, "ancestors": ancestors, "descendants": descendants}


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    person_id: int
    photos: bool = True
    sources: bool = True
    notes: bool = True
    anonymize_living: bool = False  # Nutzerwahl: Standard aus, Häkchen im Panel
    generations: int | None = Field(None, ge=1, le=MAX_GENERATIONS)  # None = alle (nur Listen)

    def options(self) -> ReportOptions:
        return ReportOptions(
            photos=self.photos,
            sources=self.sources,
            notes=self.notes,
            anonymize_living=self.anonymize_living,
            generations=self.generations,
        )


class ReportSaveResult(BaseModel):
    saved: str | None  # Dateiname am gewählten Ort; None = im Dialog abgebrochen
    pages: int


class ReportSummary(BaseModel):
    living_main: bool  # Hauptperson gilt als lebend → Hinweis im Panel


def _not_found(person_id: int) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": "person_not_found", "message": f"Person {person_id} wurde nicht gefunden."},
    )


def _build(
    kind: ReportKind, body: ReportRequest, request: Request, session: SessionDep
) -> tuple[Report, RenderedPdf]:
    workspace = get_workspace(request)
    index = TreeIndex.load(
        session, workspace.paths.photo_dir, body.options(), tree_name=workspace.tree.name
    )
    try:
        report = BUILDERS[kind](index, body.person_id)
    except LookupError:
        raise _not_found(body.person_id) from None
    return report, render_pdf(report)


def _disposition(filename: str) -> str:
    """Dateiname für den Download: ASCII-Fassung plus UTF-8-Fassung (RFC 6266/5987)."""
    plain = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode("ascii")
    plain = plain.replace('"', "").replace("\\", "") or "Bericht.pdf"
    return f"attachment; filename=\"{plain}\"; filename*=utf-8''{quote(filename, safe='')}"


@router.get("/summary")
def report_summary(person_id: int, session: SessionDep) -> ReportSummary:
    try:
        person = get_person(session, person_id)
    except NotFoundError:  # hier mit eigenem Code, wie die Berichte selbst
        raise _not_found(person_id) from None
    return ReportSummary(living_main=is_living(person, date.today()))


# Sync-Funktionen: FastAPI führt sie im Threadpool aus – der PDF-Satz blockiert nicht den Server.
@router.get("/{kind}")
def download_report(
    kind: ReportKind,
    query: Annotated[ReportRequest, Query()],
    request: Request,
    session: SessionDep,
) -> Response:
    report, pdf = _build(kind, query, request, session)
    headers = {
        "Content-Disposition": _disposition(report.filename),
        PAGES_HEADER: str(pdf.pages),
    }
    return Response(content=pdf.data, media_type="application/pdf", headers=headers)


@router.post("/{kind}/save")
def save_report(
    kind: ReportKind, body: ReportRequest, request: Request, session: SessionDep
) -> ReportSaveResult:
    dialog: SaveDialog | None = request.app.state.save_dialog
    if dialog is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "no_save_dialog",
                "message": "Speichern-Dialog ist nur im Programmfenster verfügbar.",
            },
        )
    report, pdf = _build(kind, body, request, session)
    target = dialog(report.filename)
    if target is None:
        return ReportSaveResult(saved=None, pages=0)
    target.write_bytes(pdf.data)
    return ReportSaveResult(saved=target.name, pages=pdf.pages)

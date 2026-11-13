import re
import shutil
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.domain.living import is_living
from stammbaum.services.backup import create_backup
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api", tags=["Dateien"])

# Nativer „Speichern unter“-Dialog (nur im pywebview-Fenster, siehe window.py):
# bekommt einen Dateinamen-Vorschlag, liefert den gewählten Pfad oder None bei Abbruch.
SaveDialog = Callable[[str], Path | None]

GEDCOM_NAME = "stammbaum.ged"


def _gedcom(session: SessionDep, anonymize_living: bool) -> str:
    return export_gedcom(
        list_persons(session), list_families(session), anonymize_living=anonymize_living
    )


def _backup(request: Request) -> Path:
    workspace = get_workspace(request)
    paths = workspace.paths
    return create_backup(workspace.engine, paths.backup_dir, paths.photo_dir)


class GedcomSummary(BaseModel):
    living: int
    total: int


@router.get("/export/gedcom/summary")
def gedcom_summary(session: SessionDep) -> GedcomSummary:
    """Wie viele Personen beim Export als lebend gelten (Anzeige im Export-Panel)."""
    persons = list_persons(session)
    today = date.today()
    return GedcomSummary(living=sum(is_living(p, today) for p in persons), total=len(persons))


@router.get("/export/gedcom")
def export_gedcom_file(session: SessionDep, anonymize_living: bool = True) -> Response:
    """GEDCOM-Datei. Sicherer Standard: Lebende werden anonymisiert, wenn nichts anderes gesagt."""
    return Response(
        content=_gedcom(session, anonymize_living),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{GEDCOM_NAME}"'},
    )


@router.post("/backup")
def backup_database(request: Request) -> FileResponse:
    """Legt eine Sicherung (ZIP: Datenbank + Fotos) in data/backups an und liefert sie aus."""
    target = _backup(request)
    return FileResponse(target, filename=target.name, media_type="application/zip")


class Capabilities(BaseModel):
    native_save_dialog: bool


@router.get("/capabilities")
def capabilities(request: Request) -> Capabilities:
    """Was die Umgebung kann – im Fenster gibt es einen nativen Speichern-Dialog."""
    return Capabilities(native_save_dialog=request.app.state.save_dialog is not None)


class SaveRequest(BaseModel):
    # extra=forbid: Ein mitgeschickter Pfad o. Ä. wird abgelehnt, statt still ignoriert.
    model_config = ConfigDict(extra="forbid")
    kind: Literal["gedcom", "backup"]
    anonymize_living: bool = True  # nur für GEDCOM; sicherer Standard wie beim Download


class SaveResult(BaseModel):
    saved: str | None  # Dateiname am gewählten Ort; None = im Dialog abgebrochen


@router.post("/files/save")
def save_file(body: SaveRequest, request: Request, session: SessionDep) -> SaveResult:
    """Speichert Export oder Sicherung an einen Ort, den der Nutzer im nativen Dialog wählt.

    Sicherheit: Der Zielpfad kommt ausschließlich aus dem Dialog, nie aus der Anfrage.
    Ohne Dialog (Browserbetrieb) gibt es den Endpunkt nicht.
    """
    dialog: SaveDialog | None = request.app.state.save_dialog
    if dialog is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "no_save_dialog",
                "message": "Speichern-Dialog ist nur im Programmfenster verfügbar.",
            },
        )

    if body.kind == "gedcom":
        target = dialog(GEDCOM_NAME)
        if target is not None:
            target.write_text(_gedcom(session, body.anonymize_living), encoding="utf-8")
    else:
        # Wie im Browser: Die Sicherung landet immer auch in data/backups.
        backup = _backup(request)
        target = dialog(backup.name)
        if target is not None:
            shutil.copyfile(backup, target)
    return SaveResult(saved=None if target is None else target.name)


# --- Bild der aktuellen Ansicht (Plan 6, Schritt 6) ---
# Das Frontend erzeugt PNG/SVG/PDF selbst; im Fenster reicht es die Bytes hierher, weil nur das
# Backend den nativen Dialog öffnen kann. Geprüft wird die Dateisignatur, damit über diesen Weg
# nichts anderes als ein Bild geschrieben wird.
MAX_IMAGE_BYTES = 50 * 1024 * 1024

ImageFormat = Literal["png", "svg", "pdf"]

_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "pdf": (b"%PDF-",),
    "svg": (b"<svg", b"<?xml"),
}


def _safe_name(name: str) -> str:
    """Dateinamen-Vorschlag aus dem Ansichtsnamen: nur Buchstaben, Ziffern, Leerzeichen, - und _."""
    cleaned = " ".join(re.sub(r"[^\w\- ]", " ", name).split())[:60].strip()
    return cleaned or "stammbaum"


def _invalid(message: str, status: int = 422) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": "invalid_image", "message": message})


@router.post("/files/save-image")
async def save_image(request: Request, format: ImageFormat, name: str = "") -> SaveResult:
    """Speichert ein vom Frontend erzeugtes Bild an einen im Dialog gewählten Ort."""
    dialog: SaveDialog | None = request.app.state.save_dialog
    if dialog is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "no_save_dialog",
                "message": "Speichern-Dialog ist nur im Programmfenster verfügbar.",
            },
        )
    declared = int(request.headers.get("content-length") or 0)
    if declared > MAX_IMAGE_BYTES:
        raise _invalid("Das Bild ist zu groß.", 413)
    content = await request.body()
    if len(content) > MAX_IMAGE_BYTES:
        raise _invalid("Das Bild ist zu groß.", 413)
    if not content.lstrip().startswith(_SIGNATURES[format]):
        raise _invalid("Der Inhalt passt nicht zum Bildformat.")

    # Dialog und Schreiben blockieren → nicht im Event-Loop ausführen.
    target = await run_in_threadpool(dialog, f"{_safe_name(name)}.{format}")
    if target is not None:
        await run_in_threadpool(target.write_bytes, content)
    return SaveResult(saved=None if target is None else target.name)

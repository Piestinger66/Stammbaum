import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict

from stammbaum.api.deps import SessionDep
from stammbaum.services.backup import create_backup
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api", tags=["Dateien"])

# Nativer „Speichern unter“-Dialog (nur im pywebview-Fenster, siehe window.py):
# bekommt einen Dateinamen-Vorschlag, liefert den gewählten Pfad oder None bei Abbruch.
SaveDialog = Callable[[str], Path | None]

GEDCOM_NAME = "stammbaum.ged"


def _gedcom(session: SessionDep) -> str:
    return export_gedcom(list_persons(session), list_families(session))


def _backup(request: Request) -> Path:
    settings = request.app.state.settings
    return create_backup(request.app.state.engine, settings.backup_dir, settings.photo_dir)


@router.get("/export/gedcom")
def export_gedcom_file(session: SessionDep) -> Response:
    return Response(
        content=_gedcom(session),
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
            target.write_text(_gedcom(session), encoding="utf-8")
    else:
        # Wie im Browser: Die Sicherung landet immer auch in data/backups.
        backup = _backup(request)
        target = dialog(backup.name)
        if target is not None:
            shutil.copyfile(backup, target)
    return SaveResult(saved=None if target is None else target.name)

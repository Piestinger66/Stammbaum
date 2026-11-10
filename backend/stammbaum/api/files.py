from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, Response

from stammbaum.api.deps import SessionDep
from stammbaum.services.backup import create_backup
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api", tags=["Dateien"])


@router.get("/export/gedcom")
def export_gedcom_file(session: SessionDep) -> Response:
    content = export_gedcom(list_persons(session), list_families(session))
    return Response(
        content=content,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="stammbaum.ged"'},
    )


@router.post("/backup")
def backup_database(request: Request) -> FileResponse:
    """Legt eine Sicherung (ZIP: Datenbank + Fotos) in data/backups an und liefert sie aus."""
    settings = request.app.state.settings
    target = create_backup(request.app.state.engine, settings.backup_dir, settings.photo_dir)
    return FileResponse(target, filename=target.name, media_type="application/zip")

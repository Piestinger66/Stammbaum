"""Sicherungen auflisten, wiederherstellen und löschen (Plan 8)."""

import secrets
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from stammbaum.api.deps import WorkspaceDep
from stammbaum.schemas import BackupOut, RestoreResult
from stammbaum.services.backup import BACKUP_NAME, list_backups
from stammbaum.services.restore import restore_backup
from stammbaum.workspace import Workspace

router = APIRouter(prefix="/api/backups", tags=["Sicherungen"])

# Grenze für hochgeladene Sicherungen. Eine echte Sicherung ist wenige MB groß.
MAX_UPLOAD_BYTES = 1024**3


def _error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def _backup_path(ws: Workspace, name: str) -> Path:
    """Nur Namen nach Muster, nur im Sicherungsordner des geöffneten Baums."""
    if not BACKUP_NAME.match(name):
        raise _error(422, "invalid_name", "Ungültiger Name einer Sicherung.")
    path = ws.paths.backup_dir / name
    if not path.is_file():
        raise _error(404, "not_found", f"Die Sicherung „{name}“ wurde nicht gefunden.")
    return path


def _restore(ws: Workspace, zip_path: Path) -> RestoreResult:
    return RestoreResult(safety_backup=restore_backup(ws.engine, ws.paths, zip_path))


async def receive_upload(request: Request, target_path: Path) -> None:
    """Schreibt den rohen Body gestreamt in target_path; bricht bei Überschreiten der Grenze ab.
    Aufräumen der Datei ist Sache des Aufrufers (auch für „Aus Sicherung anlegen“, Plan 10)."""
    total = 0
    with open(target_path, "wb") as target:
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise _error(413, "backup_too_large", "Die Datei ist zu groß.")
            target.write(chunk)


@router.get("")
def get_backups(ws: WorkspaceDep) -> list[BackupOut]:
    return [BackupOut(**asdict(b)) for b in list_backups(ws.paths.backup_dir)]


@router.post("/restore")
async def restore_upload(request: Request, ws: WorkspaceDep) -> RestoreResult:
    """Sicherung von einer anderen Stelle (USB-Stick, Cloud) hochladen und wiederherstellen.

    Roher Body wie bei Fotos (kein python-multipart); wird gestreamt in eine Arbeitsdatei
    geschrieben und bei Überschreiten der Grenze abgebrochen.
    """
    upload = ws.paths.data_dir / f"upload-{secrets.token_hex(4)}.zip"
    try:
        await receive_upload(request, upload)
        # Wiederherstellen dauert einen Moment – nicht im Event-Loop blockieren.
        return await run_in_threadpool(_restore, ws, upload)
    finally:
        upload.unlink(missing_ok=True)


@router.post("/{name}/restore")
def restore_by_name(name: str, ws: WorkspaceDep) -> RestoreResult:
    return _restore(ws, _backup_path(ws, name))


@router.delete("/{name}", status_code=204)
def delete_backup(name: str, ws: WorkspaceDep) -> Response:
    _backup_path(ws, name).unlink()
    return Response(status_code=204)

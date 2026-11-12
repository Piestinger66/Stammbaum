"""Sicherungen auflisten, wiederherstellen und löschen (Plan 8)."""

import secrets
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from stammbaum.schemas import BackupOut, RestoreResult
from stammbaum.services.backup import BACKUP_NAME, list_backups
from stammbaum.services.restore import restore_backup

router = APIRouter(prefix="/api/backups", tags=["Sicherungen"])

# Grenze für hochgeladene Sicherungen. Eine echte Sicherung ist wenige MB groß.
MAX_UPLOAD_BYTES = 1024**3


def _error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def _backup_path(request: Request, name: str) -> Path:
    """Nur Namen nach Muster, nur in data/backups – keine Pfade von außen."""
    if not BACKUP_NAME.match(name):
        raise _error(422, "invalid_name", "Ungültiger Name einer Sicherung.")
    path = request.app.state.settings.backup_dir / name
    if not path.is_file():
        raise _error(404, "not_found", f"Die Sicherung „{name}“ wurde nicht gefunden.")
    return path


def _restore(request: Request, zip_path: Path) -> RestoreResult:
    state = request.app.state
    return RestoreResult(safety_backup=restore_backup(state.engine, state.settings, zip_path))


@router.get("")
def get_backups(request: Request) -> list[BackupOut]:
    return [BackupOut(**asdict(b)) for b in list_backups(request.app.state.settings.backup_dir)]


@router.post("/restore")
async def restore_upload(request: Request) -> RestoreResult:
    """Sicherung von einer anderen Stelle (USB-Stick, Cloud) hochladen und wiederherstellen.

    Roher Body wie bei Fotos (kein python-multipart); wird gestreamt in eine Arbeitsdatei
    geschrieben und bei Überschreiten der Grenze abgebrochen.
    """
    settings = request.app.state.settings
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    upload = settings.data_dir / f"upload-{secrets.token_hex(4)}.zip"
    try:
        total = 0
        with open(upload, "wb") as target:
            async for chunk in request.stream():
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise _error(413, "backup_too_large", "Die Datei ist zu groß.")
                target.write(chunk)
        # Wiederherstellen dauert einen Moment – nicht im Event-Loop blockieren.
        return await run_in_threadpool(_restore, request, upload)
    finally:
        upload.unlink(missing_ok=True)


@router.post("/{name}/restore")
def restore_by_name(name: str, request: Request) -> RestoreResult:
    return _restore(request, _backup_path(request, name))


@router.delete("/{name}", status_code=204)
def delete_backup(name: str, request: Request) -> Response:
    _backup_path(request, name).unlink()
    return Response(status_code=204)

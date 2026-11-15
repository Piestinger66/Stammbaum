"""Mehrere Stammbäume: auflisten, anlegen (leer, aus Sicherung oder aus GEDCOM-Datei),
umbenennen, öffnen, löschen (Plan 10, Schritte 4–5; Plan 12, Schritt 5)."""

import secrets
from functools import partial
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from stammbaum.api.backups import MAX_UPLOAD_BYTES, receive_upload
from stammbaum.schemas import GedcomImportOut, GedcomReportOut, TreeInfoOut, TreeNameIn
from stammbaum.trees import TreeInfo, create_tree, list_trees, validate_name
from stammbaum.workspace import TreeManager

router = APIRouter(prefix="/api/trees", tags=["Stammbäume"])


def _manager(request: Request) -> TreeManager:
    return request.app.state.trees


def _out(tree: TreeInfo, manager: TreeManager) -> TreeInfoOut:
    return TreeInfoOut(id=tree.id, name=tree.name, current=tree.id == manager.current.tree.id)


@router.get("")
def get_trees(request: Request) -> list[TreeInfoOut]:
    manager = _manager(request)
    return [_out(tree, manager) for tree in list_trees(request.app.state.settings)]


@router.post("", status_code=201)
def post_tree(data: TreeNameIn, request: Request) -> TreeInfoOut:
    """Legt einen leeren Baum an, öffnet ihn aber nicht – das macht die Oberfläche danach."""
    return _out(create_tree(request.app.state.settings, data.name), _manager(request))


@router.put("/{tree_id}")
def put_tree(tree_id: str, data: TreeNameIn, request: Request) -> TreeInfoOut:
    manager = _manager(request)
    return _out(manager.rename(tree_id, data.name), manager)


@router.post("/{tree_id}/open")
def open_tree(tree_id: str, request: Request) -> TreeInfoOut:
    manager = _manager(request)
    return _out(manager.switch(tree_id).tree, manager)


@router.post("/from-backup", status_code=201)
async def post_tree_from_backup(request: Request, name: str) -> TreeInfoOut:
    """Neuer Baum aus einer Sicherung. Roher Body (ZIP) wie beim Wiederherstellen, Name als
    Query-Parameter. Der Name wird VOR dem Hochladen geprüft."""
    root = request.app.state.settings
    manager = _manager(request)
    validate_name(name, [tree.name for tree in list_trees(root)])
    upload = root.data_dir / f"upload-{secrets.token_hex(4)}.zip"
    try:
        await receive_upload(request, upload)
        # Entpacken, prüfen, migrieren dauert – nicht im Event-Loop blockieren.
        tree = await run_in_threadpool(manager.create_from_backup, name, upload)
        return _out(tree, manager)
    finally:
        upload.unlink(missing_ok=True)


@router.post("/from-gedcom", status_code=201)
async def post_tree_from_gedcom(
    request: Request, name: str, pick: str | None = None
) -> GedcomImportOut:
    """Neuer Baum aus einer GEDCOM-Datei (Plan 12) – `.ged`, ZIP oder GEDZIP (Plan 14).

    Zwei Wege: `pick` = Einmal-Kennung aus POST /api/files/pick-gedcom (Programmfenster) – der
    Server liest die Datei an ihrem Ort und findet Fotos daneben. Ohne `pick`: roher Body, wie
    „Aus Sicherung“ (Fotos dann nur aus einem ZIP). Name als Query-Parameter. Antwort mit
    Importbericht. Der Baum wird nicht geöffnet."""
    root = request.app.state.settings
    manager = _manager(request)
    validate_name(name, [tree.name for tree in list_trees(root)])  # vor dem Verbrauch von pick
    if pick is not None:
        path = request.app.state.picks.take(pick)
        if path is None or not path.is_file():
            raise HTTPException(
                status_code=410,
                detail={"code": "pick_expired", "message": "Bitte die Datei erneut auswählen."},
            )
        if path.stat().st_size > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail={"code": "gedcom_too_large", "message": "Die Datei ist zu groß."},
            )
        return await _create(manager, name, path, folder=True)

    upload = root.data_dir / f"upload-{secrets.token_hex(4)}.ged"
    try:
        await receive_upload(request, upload)
        return await _create(manager, name, upload, folder=False)
    finally:
        upload.unlink(missing_ok=True)


async def _create(manager: TreeManager, name: str, path: Path, *, folder: bool) -> GedcomImportOut:
    tree, report = await run_in_threadpool(
        partial(manager.create_from_gedcom, name, path, folder=folder)
    )
    return GedcomImportOut(
        tree=_out(tree, manager),
        report=GedcomReportOut.model_validate(report, from_attributes=True),
    )


@router.post("/{tree_id}/delete", status_code=204)
def delete_tree(tree_id: str, data: TreeNameIn, request: Request) -> Response:
    """Nur nicht geöffnete Bäume; der Name muss zur Bestätigung eingetippt sein."""
    _manager(request).delete(tree_id, data.name)
    return Response(status_code=204)


@router.post("/testfamily")
def load_testfamily(request: Request) -> TreeInfoOut:
    """Testfamilie laden und öffnen; ersetzt nur einen vorhandenen Baum „Testfamilie“."""
    manager = _manager(request)
    return _out(manager.load_testfamily().tree, manager)

import re
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.domain.living import is_living
from stammbaum.services.backup import create_backup
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import build_gedcom
from stammbaum.services.gedcom_package import (
    PackageKind,
    available_photos,
    available_scans,
    write_package,
)
from stammbaum.services.persons import list_persons
from stammbaum.services.research import list_tasks
from stammbaum.services.scans import is_scan_name
from stammbaum.services.sources import all_citations, list_sources

router = APIRouter(prefix="/api", tags=["Dateien"])

# Nativer „Speichern unter“-Dialog (nur im pywebview-Fenster, siehe window.py):
# bekommt einen Dateinamen-Vorschlag, liefert den gewählten Pfad oder None bei Abbruch.
SaveDialog = Callable[[str], Path | None]
# Nativer „Öffnen“-Dialog (Wunschliste 7): bekommt Startordner und Dateitypen (wie pywebview,
# z. B. "Sicherung (*.zip)"; pywebview erlaubt in der Beschreibung nur Buchstaben, Ziffern und
# Leerzeichen), liefert den gewählten Pfad oder None bei Abbruch.
OpenDialog = Callable[[Path, tuple[str, ...]], Path | None]
ZIP_TYPES = ("Sicherung (*.zip)", "Alle Dateien (*.*)")
# .gdz = GEDZIP (GEDCOM 7.0 + Medien), .zip = GEDCOM mit Fotos (Plan 14)
GEDCOM_TYPES = ("GEDCOM Datei (*.ged;*.gedcom;*.gdz;*.zip)", "Alle Dateien (*.*)")

GEDCOM_NAME = "stammbaum.ged"
# Plan 16: Mit Fotos wird ein Archiv daraus – ZIP für 5.5.1, GEDZIP für 7.0.
PACKAGE_KIND: dict[str, PackageKind] = {"5.5.1": "zip", "7.0": "gdz"}
PHOTO_COUNT_HEADER = "X-Stammbaum-Fotos"
GedcomVersion = Literal["5.5.1", "7.0"]


@dataclass
class _Export:
    text: str
    photos: list[str]
    package: PackageKind | None  # None = reine .ged-Datei

    @property
    def filename(self) -> str:
        return GEDCOM_NAME if self.package is None else f"stammbaum.{self.package}"


def _gedcom(
    request: Request,
    session: SessionDep,
    anonymize_living: bool,
    version: GedcomVersion = "5.5.1",
    photos: bool = False,
) -> _Export:
    persons = list_persons(session)
    citations = all_citations(session)
    photo_dir = get_workspace(request).paths.photo_dir
    available = (
        available_photos(persons, photo_dir) | available_scans(citations, photo_dir)
        if photos
        else None
    )
    result = build_gedcom(
        persons,
        list_families(session),
        version=version,
        photos=available,
        anonymize_living=anonymize_living,
        sources=list_sources(session),
        citations=citations,
        tasks=list_tasks(session),
    )
    return _Export(result.text, result.photos, PACKAGE_KIND[version] if photos else None)


def _write(export: _Export, request: Request, target: Path) -> None:
    if export.package is None:
        target.write_bytes(export.text.encode("utf-8"))
    else:
        photo_dir = get_workspace(request).paths.photo_dir
        write_package(target, export.text, export.photos, photo_dir, export.package)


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
def export_gedcom_file(
    request: Request,
    session: SessionDep,
    anonymize_living: bool = True,
    version: GedcomVersion = "5.5.1",
    photos: bool = False,
) -> Response:
    """GEDCOM-Datei, mit photos=true als Archiv samt Fotos (Plan 16). Sicherer Standard: Lebende
    werden anonymisiert, wenn nichts anderes gesagt. Fotoanzahl im Header X-Stammbaum-Fotos."""
    export = _gedcom(request, session, anonymize_living, version, photos)
    # Nur Personenfotos zählen – Scans zu Belegen (Plan 18) reisen mit, sind aber keine Fotos.
    count = sum(1 for name in export.photos if not is_scan_name(name))
    headers = {PHOTO_COUNT_HEADER: str(count)}
    if export.package is None:
        headers["Content-Disposition"] = f'attachment; filename="{export.filename}"'
        return Response(
            content=export.text, media_type="text/plain; charset=utf-8", headers=headers
        )
    # Archiv auf der Platte statt im Arbeitsspeicher (viele Fotos); nach dem Senden löschen.
    with tempfile.NamedTemporaryFile(suffix=f".{export.package}", delete=False) as handle:
        temp = Path(handle.name)
    try:
        _write(export, request, temp)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
    return FileResponse(
        temp,
        filename=export.filename,
        media_type="application/zip",
        headers=headers,
        background=BackgroundTask(temp.unlink, missing_ok=True),
    )


@router.post("/backup")
def backup_database(request: Request) -> FileResponse:
    """Legt eine Sicherung (ZIP: Datenbank + Fotos) in data/backups an und liefert sie aus."""
    target = _backup(request)
    return FileResponse(target, filename=target.name, media_type="application/zip")


class Capabilities(BaseModel):
    native_save_dialog: bool
    native_open_dialog: bool


@router.get("/capabilities")
def capabilities(request: Request) -> Capabilities:
    """Was die Umgebung kann – im Fenster gibt es native Speichern- und Öffnen-Dialoge."""
    return Capabilities(
        native_save_dialog=request.app.state.save_dialog is not None,
        native_open_dialog=request.app.state.open_dialog is not None,
    )


ZIP_SIGNATURE = b"PK\x03\x04"


def _open_dialog(request: Request) -> OpenDialog:
    dialog: OpenDialog | None = request.app.state.open_dialog
    if dialog is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "no_open_dialog",
                "message": "Öffnen-Dialog ist nur im Programmfenster verfügbar.",
            },
        )
    return dialog


class PickedFile(BaseModel):
    token: str  # Einmal-Kennung für POST /api/trees/from-gedcom?pick=…
    name: str  # nur der Dateiname (Vorschlag für den Baumnamen), nie der Pfad


@router.post("/files/pick-gedcom", response_model=None)
async def pick_gedcom(request: Request) -> PickedFile | Response:
    """Nativer Öffnen-Dialog für eine GEDCOM-Datei (Plan 12), auch ZIP/GEDZIP (Plan 14). Sie
    kommt aus einem anderen Programm, daher Start im Download-Ordner (sonst im Benutzerordner).

    Antwort ist nicht die Datei, sondern eine Einmal-Kennung: Der Server merkt sich den Pfad,
    damit der Import Fotos neben einer losen .ged findet (siehe picks.py). Geprüft wird die
    Datei erst beim Anlegen des Baums (POST /api/trees/from-gedcom)."""
    dialog = _open_dialog(request)
    downloads = Path.home() / "Downloads"
    start_dir = downloads if downloads.is_dir() else Path.home()
    chosen = await run_in_threadpool(dialog, start_dir, GEDCOM_TYPES)
    if chosen is None:
        return Response(status_code=204)
    return PickedFile(token=request.app.state.picks.put(chosen), name=chosen.name)


@router.post("/files/pick-zip", response_model=None)
async def pick_zip(request: Request, start: Literal["backups", "deleted"]) -> Response:
    """Öffnet den nativen Öffnen-Dialog im passenden Datenordner und liefert die gewählte
    ZIP-Datei zurück; das Frontend reicht sie dann wie eine hochgeladene Datei weiter
    (Wiederherstellen, Aus Sicherung anlegen) – geprüft wird dort wie bisher.

    Startordner: „backups“ = Sicherungen des geöffneten Baums, „deleted“ = Sicherungen
    gelöschter Bäume (gibt es den Ordner noch nicht: alle Bäume). Sicherheit: Der Pfad kommt nur
    aus dem Dialog, der Startordner nur aus dieser festen Auswahl.
    """
    dialog = _open_dialog(request)
    root = request.app.state.settings
    if start == "backups":
        start_dir = get_workspace(request).paths.backup_dir
        start_dir.mkdir(parents=True, exist_ok=True)
    else:
        start_dir = root.deleted_dir if root.deleted_dir.is_dir() else root.trees_dir

    chosen = await run_in_threadpool(dialog, start_dir, ZIP_TYPES)
    if chosen is None:
        return Response(status_code=204)
    with open(chosen, "rb") as file:
        is_zip = file.read(len(ZIP_SIGNATURE)) == ZIP_SIGNATURE
    if not is_zip:
        raise HTTPException(
            status_code=422,
            detail={"code": "not_a_zip", "message": "Bitte eine Sicherung (ZIP-Datei) wählen."},
        )
    return FileResponse(chosen, filename=chosen.name, media_type="application/zip")


class SaveRequest(BaseModel):
    # extra=forbid: Ein mitgeschickter Pfad o. Ä. wird abgelehnt, statt still ignoriert.
    model_config = ConfigDict(extra="forbid")
    kind: Literal["gedcom", "backup"]
    # Nur für GEDCOM: sicherer Standard wie beim Download; Format und Fotos (Plan 16).
    anonymize_living: bool = True
    version: GedcomVersion = "5.5.1"
    photos: bool = False


class SaveResult(BaseModel):
    saved: str | None  # Dateiname am gewählten Ort; None = im Dialog abgebrochen


class GedcomSaveResult(SaveResult):
    photos: int  # Anzahl mitgegebener Fotos (Plan 16)


@router.post("/files/save")
def save_file(
    body: SaveRequest, request: Request, session: SessionDep
) -> GedcomSaveResult | SaveResult:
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
        export = _gedcom(request, session, body.anonymize_living, body.version, body.photos)
        target = dialog(export.filename)
        if target is not None:
            _write(export, request, target)
        return GedcomSaveResult(
            saved=None if target is None else target.name,
            photos=sum(1 for n in export.photos if not is_scan_name(n)),
        )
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

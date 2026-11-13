from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.api.photos import photo_body
from stammbaum.errors import NotFoundError
from stammbaum.schemas import (
    CardColors,
    Position,
    TextIn,
    TextOut,
    ViewCreate,
    ViewDetail,
    ViewOut,
    ViewUpdate,
)
from stammbaum.services import backgrounds, photos
from stammbaum.services import views as service

router = APIRouter(prefix="/api/views", tags=["Ansichten"])


@router.get("")
def list_views(session: SessionDep) -> list[ViewOut]:
    """Alle Ansichten (ohne Positionen). Legt bei Bedarf „Ganzer Baum“ an."""
    return [ViewOut.model_validate(v) for v in service.list_views(session)]


@router.post("", status_code=201)
def create_view(data: ViewCreate, request: Request, session: SessionDep) -> ViewDetail:
    view = service.create_view(session, data)
    if data.copy_from is not None:
        source = service.get_view(session, data.copy_from)
        backgrounds.copy_background(session, source, view, _photo_dir(request))
    return service.view_detail(session, view)


@router.get("/{view_id}")
def get_view(view_id: int, session: SessionDep) -> ViewDetail:
    return service.view_detail(session, service.get_view(session, view_id))


@router.patch("/{view_id}")
def update_view(view_id: int, data: ViewUpdate, session: SessionDep) -> ViewOut:
    return ViewOut.model_validate(service.update_view(session, view_id, data))


@router.delete("/{view_id}", status_code=204)
def delete_view(view_id: int, request: Request, session: SessionDep) -> None:
    path = backgrounds.background_file(service.get_view(session, view_id), _photo_dir(request))
    service.delete_view(session, view_id)
    if path is not None:  # Datei erst nach erfolgreichem Löschen entfernen
        path.unlink(missing_ok=True)


# --- Hintergrundbild (Plan 6, Schritt 5) -----------------------------------------------


def _photo_dir(request: Request):
    return get_workspace(request).paths.photo_dir


@router.put("/{view_id}/background")
def upload_background(
    view_id: int,
    request: Request,
    data: Annotated[bytes, Depends(photo_body)],
    session: SessionDep,
) -> ViewOut:
    """Hintergrundbild hochladen (roher Body wie bei Personenfotos); ersetzt ein vorhandenes."""
    view = service.get_view(session, view_id)
    backgrounds.save_background(session, view, data, _photo_dir(request))
    return ViewOut.model_validate(view)


@router.get("/{view_id}/background")
def get_background(view_id: int, request: Request, session: SessionDep) -> FileResponse:
    path = backgrounds.background_file(service.get_view(session, view_id), _photo_dir(request))
    if path is None or not path.is_file():
        raise NotFoundError("Hintergrundbild der Ansicht", view_id)
    return FileResponse(
        path, media_type=photos.media_type(path), headers={"X-Content-Type-Options": "nosniff"}
    )


@router.delete("/{view_id}/background", status_code=204)
def delete_background(view_id: int, request: Request, session: SessionDep) -> None:
    view = service.get_view(session, view_id)
    backgrounds.remove_background(session, view, _photo_dir(request))


@router.put("/{view_id}/positions", status_code=204)
def save_positions(view_id: int, positions: list[Position], session: SessionDep) -> None:
    """Setzt die genannten Kartenpositionen; nicht genannte bleiben unverändert."""
    service.save_positions(session, view_id, positions)


@router.put("/{view_id}/colors", status_code=204)
def set_card_colors(view_id: int, data: CardColors, session: SessionDep) -> None:
    """Kartenfarbe für mehrere Personen dieser Ansicht setzen oder entfernen."""
    service.set_card_colors(session, view_id, data)


@router.post("/{view_id}/texts", status_code=201)
def create_text(view_id: int, data: TextIn, session: SessionDep) -> TextOut:
    """Freier Text auf der Zeichenfläche dieser Ansicht."""
    return TextOut.model_validate(service.create_text(session, view_id, data))


@router.put("/{view_id}/texts/{text_id}")
def update_text(view_id: int, text_id: int, data: TextIn, session: SessionDep) -> TextOut:
    return TextOut.model_validate(service.update_text(session, view_id, text_id, data))


@router.delete("/{view_id}/texts/{text_id}", status_code=204)
def delete_text(view_id: int, text_id: int, session: SessionDep) -> None:
    service.delete_text(session, view_id, text_id)

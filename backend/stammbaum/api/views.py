from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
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
from stammbaum.services import views as service

router = APIRouter(prefix="/api/views", tags=["Ansichten"])


@router.get("")
def list_views(session: SessionDep) -> list[ViewOut]:
    """Alle Ansichten (ohne Positionen). Legt bei Bedarf „Ganzer Baum“ an."""
    return [ViewOut.model_validate(v) for v in service.list_views(session)]


@router.post("", status_code=201)
def create_view(data: ViewCreate, session: SessionDep) -> ViewDetail:
    return service.view_detail(session, service.create_view(session, data))


@router.get("/{view_id}")
def get_view(view_id: int, session: SessionDep) -> ViewDetail:
    return service.view_detail(session, service.get_view(session, view_id))


@router.patch("/{view_id}")
def update_view(view_id: int, data: ViewUpdate, session: SessionDep) -> ViewOut:
    return ViewOut.model_validate(service.update_view(session, view_id, data))


@router.delete("/{view_id}", status_code=204)
def delete_view(view_id: int, session: SessionDep) -> None:
    service.delete_view(session, view_id)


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

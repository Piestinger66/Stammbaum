from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
from stammbaum.schemas import Position, ViewCreate, ViewDetail, ViewOut, ViewUpdate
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

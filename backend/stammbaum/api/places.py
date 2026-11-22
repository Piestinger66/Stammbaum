"""Ortsverzeichnis (Plan 19)."""

from fastapi import APIRouter
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Place
from stammbaum.schemas import PlaceIn, PlaceMerge, PlaceOut, PlaceUse
from stammbaum.services import places as service

router = APIRouter(prefix="/api/places", tags=["Orte"])


def to_place_out(place: Place, uses: int) -> PlaceOut:
    return PlaceOut.model_validate(place).model_copy(update={"uses": uses})


def _one_place(session: Session, place: Place) -> PlaceOut:
    return to_place_out(place, service.use_counts(session).get(place.id, 0))


@router.get("")
def list_places(session: SessionDep) -> list[PlaceOut]:
    counts = service.use_counts(session)
    return [to_place_out(p, counts.get(p.id, 0)) for p in service.list_places(session)]


@router.post("", status_code=201)
def create_place(data: PlaceIn, session: SessionDep) -> PlaceOut:
    return _one_place(session, service.create_place(session, data))


@router.get("/{place_id}")
def get_place(place_id: int, session: SessionDep) -> PlaceOut:
    return _one_place(session, service.get_place(session, place_id))


@router.put("/{place_id}")
def update_place(place_id: int, data: PlaceIn, session: SessionDep) -> PlaceOut:
    return _one_place(session, service.update_place(session, place_id, data))


@router.delete("/{place_id}", status_code=204)
def delete_place(place_id: int, session: SessionDep) -> None:
    service.delete_place(session, place_id)


@router.get("/{place_id}/uses")
def place_uses(place_id: int, session: SessionDep) -> list[PlaceUse]:
    return [PlaceUse(**u) for u in service.place_uses(session, place_id)]


@router.post("/{place_id}/merge")
def merge_place(place_id: int, data: PlaceMerge, session: SessionDep) -> PlaceOut:
    """Der Ort aus der Adresse geht im Zielort auf; Antwort ist der Zielort."""
    return _one_place(session, service.merge_places(session, place_id, data.into))

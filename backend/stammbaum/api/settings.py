from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
from stammbaum.schemas import Appearance
from stammbaum.services.settings import get_appearance, save_appearance

router = APIRouter(prefix="/api/settings", tags=["Einstellungen"])


@router.get("/appearance")
def read_appearance(session: SessionDep) -> Appearance:
    """Darstellung (Klassisch, Baum mit Ästen …) und angepasste Farben."""
    return get_appearance(session)


@router.put("/appearance")
def write_appearance(appearance: Appearance, session: SessionDep) -> Appearance:
    return save_appearance(session, appearance)

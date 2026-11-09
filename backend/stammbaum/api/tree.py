from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
from stammbaum.api.families import to_family_out
from stammbaum.api.persons import to_person_out
from stammbaum.schemas import TreeOut
from stammbaum.services.families import list_families
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api/tree", tags=["Baum"])


@router.get("")
def get_tree(session: SessionDep) -> TreeOut:
    """Alle Personen und Familien in einem Aufruf – Grundlage für die Baumansicht."""
    return TreeOut(
        persons=[to_person_out(session, p) for p in list_persons(session)],
        families=[to_family_out(session, f) for f in list_families(session)],
    )

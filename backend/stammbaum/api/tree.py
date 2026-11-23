from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
from stammbaum.api.families import to_family_out
from stammbaum.api.persons import to_person_out
from stammbaum.schemas import TreeOut
from stammbaum.services.families import list_families
from stammbaum.services.persons import list_persons
from stammbaum.services.research import open_counts
from stammbaum.services.sources import citation_counts

router = APIRouter(prefix="/api/tree", tags=["Baum"])


@router.get("")
def get_tree(session: SessionDep) -> TreeOut:
    """Alle Personen und Familien in einem Aufruf – Grundlage für die Baumansicht."""
    person_counts, family_counts = citation_counts(session)
    tasks = open_counts(session)
    return TreeOut(
        persons=[
            to_person_out(session, p, person_counts.get(p.id, {}), tasks.get(p.id, 0))
            for p in list_persons(session)
        ],
        families=[
            to_family_out(session, f, family_counts.get(f.id, {})) for f in list_families(session)
        ],
    )

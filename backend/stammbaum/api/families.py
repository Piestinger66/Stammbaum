from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.db.models import Family
from stammbaum.schemas import FamilyIn, FamilyOut, WarningOut
from stammbaum.services import families as service
from stammbaum.services.scans import remove_orphan_scans
from stammbaum.services.sources import counts_for
from stammbaum.services.warnings import family_warnings

router = APIRouter(prefix="/api/families", tags=["Familien"])


def to_family_out(
    session: Session, family: Family, counts: dict[str, int] | None = None
) -> FamilyOut:
    if counts is None:
        counts = counts_for(session, family_id=family.id)
    warnings = [
        WarningOut(code=w.code, message=w.message) for w in family_warnings(session, family)
    ]
    return FamilyOut.model_validate(family).model_copy(
        update={"warnings": warnings, "citation_counts": counts}
    )


@router.get("")
def list_families(session: SessionDep) -> list[FamilyOut]:
    return [to_family_out(session, f) for f in service.list_families(session)]


@router.post("", status_code=201)
def create_family(data: FamilyIn, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.create_family(session, data))


@router.get("/{family_id}")
def get_family(family_id: int, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.get_family(session, family_id))


@router.put("/{family_id}")
def update_family(family_id: int, data: FamilyIn, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.update_family(session, family_id, data))


@router.delete("/{family_id}", status_code=204)
def delete_family(family_id: int, request: Request, session: SessionDep) -> None:
    service.delete_family(session, family_id)
    remove_orphan_scans(session, get_workspace(request).paths.photo_dir)

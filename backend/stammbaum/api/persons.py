from dataclasses import asdict

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep, get_workspace
from stammbaum.db.models import Person
from stammbaum.schemas import (
    PersonIn,
    PersonOut,
    PersonsDelete,
    PersonsDeleted,
    PhotoCrop,
    WarningOut,
)
from stammbaum.services import persons as service
from stammbaum.services.backup import create_backup
from stammbaum.services.photos import crop_of, photo_url
from stammbaum.services.research import open_count_of
from stammbaum.services.sources import counts_for
from stammbaum.services.warnings import person_warnings

router = APIRouter(prefix="/api/persons", tags=["Personen"])


def to_person_out(
    session: Session,
    person: Person,
    counts: dict[str, int] | None = None,
    open_tasks: int | None = None,
) -> PersonOut:
    """`counts` (Belege je Angabe) und `open_tasks` (offene Rechercheaufgaben) – beim ganzen
    Baum einmal vorab berechnet (api/tree.py), sonst hier je Person."""
    if counts is None:
        counts = counts_for(session, person_id=person.id)
    if open_tasks is None:
        open_tasks = open_count_of(session, person.id)
    warnings = [
        WarningOut(code=w.code, message=w.message) for w in person_warnings(session, person)
    ]
    crop = crop_of(person) if person.photo_path else None
    return PersonOut.model_validate(person).model_copy(
        update={
            "warnings": warnings,
            "photo_url": photo_url(person),
            "photo_crop": PhotoCrop(**asdict(crop)) if crop else None,
            "citation_counts": counts,
            "open_tasks": open_tasks,
        }
    )


@router.get("")
def list_persons(session: SessionDep) -> list[PersonOut]:
    return [to_person_out(session, p) for p in service.list_persons(session)]


@router.post("", status_code=201)
def create_person(data: PersonIn, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.create_person(session, data))


@router.get("/{person_id}")
def get_person(person_id: int, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.get_person(session, person_id))


@router.put("/{person_id}")
def update_person(person_id: int, data: PersonIn, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.update_person(session, person_id, data))


@router.delete("/{person_id}", status_code=204)
def delete_person(person_id: int, request: Request, session: SessionDep) -> None:
    service.delete_person(session, person_id, get_workspace(request).paths.photo_dir)


@router.post("/delete")
def delete_persons(data: PersonsDelete, request: Request, session: SessionDep) -> PersonsDeleted:
    """Löscht mehrere Personen in einem Schritt. Vorher entsteht eine Sicherung im Baum,
    damit sich ein Versehen zurücknehmen lässt; bei einer unbekannten ID passiert gar nichts."""
    ids = list(dict.fromkeys(data.person_ids))  # doppelte IDs nur einmal
    service.check_persons_exist(session, ids)
    paths = (workspace := get_workspace(request)).paths
    backup = create_backup(
        workspace.engine, paths.backup_dir, paths.photo_dir, reason="vor-loeschen"
    )
    service.delete_persons(session, ids, paths.photo_dir)
    return PersonsDeleted(deleted=len(ids), backup=backup.name)

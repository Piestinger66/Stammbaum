from dataclasses import asdict

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Person
from stammbaum.schemas import PersonIn, PersonOut, PhotoCrop, WarningOut
from stammbaum.services import persons as service
from stammbaum.services.photos import crop_of, photo_url
from stammbaum.services.warnings import person_warnings

router = APIRouter(prefix="/api/persons", tags=["Personen"])


def to_person_out(session: Session, person: Person) -> PersonOut:
    warnings = [
        WarningOut(code=w.code, message=w.message) for w in person_warnings(session, person)
    ]
    crop = crop_of(person) if person.photo_path else None
    return PersonOut.model_validate(person).model_copy(
        update={
            "warnings": warnings,
            "photo_url": photo_url(person),
            "photo_crop": PhotoCrop(**asdict(crop)) if crop else None,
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
    service.delete_person(session, person_id, request.app.state.settings.photo_dir)

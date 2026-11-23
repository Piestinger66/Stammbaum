"""Rechercheaufgaben (Plan 20)."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Person, ResearchTask
from stammbaum.schemas import ResearchTaskIn, ResearchTaskOut
from stammbaum.services import research as service
from stammbaum.services.warnings import display_name

router = APIRouter(tags=["Recherche"])


def to_task_out(session: Session, task: ResearchTask) -> ResearchTaskOut:
    person = session.get(Person, task.person_id) if task.person_id is not None else None
    return ResearchTaskOut.model_validate(task).model_copy(
        update={"person_name": display_name(person) if person else None}
    )


@router.get("/api/research")
def list_tasks(
    session: SessionDep, only_open: Annotated[bool, Query(alias="open")] = False
) -> list[ResearchTaskOut]:
    """Alle Aufgaben, sortiert; `?open=true` nur offene."""
    return [to_task_out(session, t) for t in service.list_tasks(session, only_open=only_open)]


@router.get("/api/persons/{person_id}/research")
def person_tasks(person_id: int, session: SessionDep) -> list[ResearchTaskOut]:
    return [to_task_out(session, t) for t in service.tasks_of(session, person_id)]


@router.post("/api/research", status_code=201)
def create_task(data: ResearchTaskIn, session: SessionDep) -> ResearchTaskOut:
    return to_task_out(session, service.create_task(session, data))


@router.get("/api/research/{task_id}")
def get_task(task_id: int, session: SessionDep) -> ResearchTaskOut:
    return to_task_out(session, service.get_task(session, task_id))


@router.put("/api/research/{task_id}")
def update_task(task_id: int, data: ResearchTaskIn, session: SessionDep) -> ResearchTaskOut:
    return to_task_out(session, service.update_task(session, task_id, data))


@router.delete("/api/research/{task_id}", status_code=204)
def delete_task(task_id: int, session: SessionDep) -> None:
    service.delete_task(session, task_id)

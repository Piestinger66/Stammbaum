"""Rechercheaufgaben verwalten (Plan 20)."""

from datetime import date, datetime

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from stammbaum.db.models import Person, ResearchTask
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import ResearchTaskIn

_FIELDS = ("person_id", "title", "done", "location", "priority", "note")

# Offen vor erledigt, dann Priorität hoch → niedrig, dann Reihenfolge des Anlegens.
_PRIORITY_RANK = case({"high": 0, "normal": 1, "low": 2}, value=ResearchTask.priority, else_=1)
_ORDER = (ResearchTask.done, _PRIORITY_RANK, ResearchTask.created_at, ResearchTask.id)


def list_tasks(session: Session, *, only_open: bool = False) -> list[ResearchTask]:
    query = select(ResearchTask).order_by(*_ORDER)
    if only_open:
        query = query.where(ResearchTask.done.is_(False))
    return list(session.scalars(query))


def tasks_of(session: Session, person_id: int) -> list[ResearchTask]:
    if session.get(Person, person_id) is None:
        raise NotFoundError("Person", person_id)
    return list(
        session.scalars(
            select(ResearchTask).where(ResearchTask.person_id == person_id).order_by(*_ORDER)
        )
    )


def get_task(session: Session, task_id: int) -> ResearchTask:
    task = session.get(ResearchTask, task_id)
    if task is None:
        raise NotFoundError("Rechercheaufgabe", task_id)
    return task


def _apply(session: Session, task: ResearchTask, data: ResearchTaskIn) -> None:
    if data.person_id is not None and session.get(Person, data.person_id) is None:
        raise DomainError("unknown_person", f"Person {data.person_id} existiert nicht.")
    was_done = bool(task.done)
    for name in _FIELDS:
        setattr(task, name, getattr(data, name))
    # „erledigt am“: beim Abhaken heute, beim Wieder-Öffnen weg; sonst unverändert
    if data.done and not was_done:
        task.done_at = date.today()
    elif not data.done:
        task.done_at = None


def create_task(session: Session, data: ResearchTaskIn) -> ResearchTask:
    task = ResearchTask(done=False, created_at=datetime.now())
    _apply(session, task, data)
    session.add(task)
    session.commit()
    return task


def update_task(session: Session, task_id: int, data: ResearchTaskIn) -> ResearchTask:
    task = get_task(session, task_id)
    _apply(session, task, data)
    session.commit()
    return task


def delete_task(session: Session, task_id: int) -> None:
    session.delete(get_task(session, task_id))
    session.commit()


def open_counts(session: Session) -> dict[int, int]:
    """Person → Anzahl offener Aufgaben, in einer Abfrage für den ganzen Baum."""
    rows = session.execute(
        select(ResearchTask.person_id, func.count())
        .where(ResearchTask.done.is_(False), ResearchTask.person_id.is_not(None))
        .group_by(ResearchTask.person_id)
    )
    return {person_id: count for person_id, count in rows}


def open_count_of(session: Session, person_id: int) -> int:
    return (
        session.scalar(
            select(func.count()).where(
                ResearchTask.person_id == person_id, ResearchTask.done.is_(False)
            )
        )
        or 0
    )

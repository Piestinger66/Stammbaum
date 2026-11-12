"""Gespeicherte Ansichten: Darstellung, Klapp-Zustand und Kartenpositionen (Plan 5)."""

from typing import get_args

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from stammbaum.db.models import Person, Setting, View, ViewPosition, ViewText
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import (
    CardColors,
    Collapse,
    Position,
    PositionOut,
    StyleId,
    TextIn,
    TextOut,
    ViewCreate,
    ViewDetail,
    ViewUpdate,
)
from stammbaum.services.settings import APPEARANCE_KEY

DEFAULT_VIEW_NAME = "Ganzer Baum"


def _legacy_style(session: Session) -> str:
    """Bis Plan 4 stand die gewählte Darstellung in der Einstellung "appearance"."""
    row = session.get(Setting, APPEARANCE_KEY)
    style = row.value.get("style") if row is not None and isinstance(row.value, dict) else None
    return style if style in get_args(StyleId) else "classic"


def list_views(session: Session) -> list[View]:
    """Alle Ansichten; gibt es noch keine, wird „Ganzer Baum“ angelegt."""
    views = list(session.scalars(select(View).order_by(View.sort, View.id)))
    if not views:
        view = View(
            name=DEFAULT_VIEW_NAME,
            style=_legacy_style(session),
            collapse=Collapse().model_dump(),
            sort=0,
        )
        session.add(view)
        session.commit()
        views = [view]
    return views


def get_view(session: Session, view_id: int) -> View:
    view = session.get(View, view_id)
    if view is None:
        raise NotFoundError("Ansicht", view_id)
    return view


def _positions(session: Session, view_id: int) -> list[ViewPosition]:
    query = select(ViewPosition).where(ViewPosition.view_id == view_id)
    return list(session.scalars(query.order_by(ViewPosition.person_id)))


def _texts(session: Session, view_id: int) -> list[ViewText]:
    query = select(ViewText).where(ViewText.view_id == view_id).order_by(ViewText.id)
    return list(session.scalars(query))


def view_detail(session: Session, view: View) -> ViewDetail:
    positions = [PositionOut.model_validate(p) for p in _positions(session, view.id)]
    texts = [TextOut.model_validate(t) for t in _texts(session, view.id)]
    return ViewDetail.model_validate(view).model_copy(
        update={"positions": positions, "texts": texts}
    )


def create_view(session: Session, data: ViewCreate) -> View:
    source = None if data.copy_from is None else get_view(session, data.copy_from)
    next_sort = (session.scalar(select(func.max(View.sort))) or 0) + 1
    view = View(
        name=data.name,
        style=data.style,
        collapse=source.collapse if source else Collapse().model_dump(),
        background_opacity=source.background_opacity if source else 0.4,
        sort=next_sort,
    )
    session.add(view)
    session.flush()
    if source is not None:
        for p in _positions(session, source.id):
            session.add(
                ViewPosition(
                    view_id=view.id,
                    person_id=p.person_id,
                    x=p.x,
                    y=p.y,
                    generation=p.generation,
                    color=p.color,
                )
            )
        for t in _texts(session, source.id):
            copied = TextIn.model_validate(t, from_attributes=True)
            session.add(ViewText(view_id=view.id, **copied.model_dump()))
    session.commit()
    return view


def update_view(session: Session, view_id: int, data: ViewUpdate) -> View:
    view = get_view(session, view_id)
    if data.name is not None:
        view.name = data.name
    if data.style is not None:
        view.style = data.style
    if data.collapse is not None:
        view.collapse = data.collapse.model_dump()
    if data.background_opacity is not None:
        view.background_opacity = data.background_opacity
    session.commit()
    return view


def delete_view(session: Session, view_id: int) -> None:
    view = get_view(session, view_id)
    if session.scalar(select(func.count()).select_from(View)) <= 1:
        raise DomainError("last_view", "Die letzte Ansicht kann nicht gelöscht werden.")
    session.delete(view)  # Positionen per ON DELETE CASCADE
    session.commit()


def save_positions(session: Session, view_id: int, positions: list[Position]) -> None:
    """Setzt die genannten Positionen (anlegen oder überschreiben); andere bleiben."""
    get_view(session, view_id)
    ids = {p.person_id for p in positions}
    known = set(session.scalars(select(Person.id).where(Person.id.in_(ids))))
    unknown = sorted(ids - known)
    if unknown:
        raise DomainError("unknown_person", f"Unbekannte Person(en): {unknown}")
    existing = {p.person_id: p for p in _positions(session, view_id)}
    for p in positions:
        row = existing.get(p.person_id)
        if row is None:
            session.add(ViewPosition(view_id=view_id, **p.model_dump()))
        else:  # nur Lage ändern – die Kartenfarbe bleibt
            row.x, row.y, row.generation = p.x, p.y, p.generation
    session.commit()


def set_card_colors(session: Session, view_id: int, data: CardColors) -> None:
    """Kartenfarbe (Plan 6, Schritt 3b) für Personen setzen, die in der Ansicht platziert sind."""
    get_view(session, view_id)
    rows = {p.person_id: p for p in _positions(session, view_id)}
    missing = sorted(set(data.person_ids) - rows.keys())
    if missing:
        raise DomainError("unknown_person", f"Nicht in dieser Ansicht platziert: {missing}")
    for person_id in data.person_ids:
        rows[person_id].color = data.color
    session.commit()


# --- Freie Texte (Plan 6, Schritt 3) ---------------------------------------------------


def _get_text(session: Session, view_id: int, text_id: int) -> ViewText:
    text = session.get(ViewText, text_id)
    if text is None or text.view_id != view_id:
        raise NotFoundError("Text", text_id)
    return text


def create_text(session: Session, view_id: int, data: TextIn) -> ViewText:
    get_view(session, view_id)
    text = ViewText(view_id=view_id, **data.model_dump())
    session.add(text)
    session.commit()
    return text


def update_text(session: Session, view_id: int, text_id: int, data: TextIn) -> ViewText:
    text = _get_text(session, view_id, text_id)
    for name, value in data.model_dump().items():
        setattr(text, name, value)
    session.commit()
    return text


def delete_text(session: Session, view_id: int, text_id: int) -> None:
    session.delete(_get_text(session, view_id, text_id))
    session.commit()

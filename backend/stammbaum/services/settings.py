"""Einstellungen lesen und speichern (Tabelle setting, Werte als JSON)."""

from sqlalchemy.orm import Session

from stammbaum.db.models import Setting
from stammbaum.schemas import Appearance

APPEARANCE_KEY = "appearance"


def get_appearance(session: Session) -> Appearance:
    row = session.get(Setting, APPEARANCE_KEY)
    # Gespeicherter Wert wird erneut validiert – z. B. falls eine Darstellung entfernt wurde.
    return Appearance() if row is None else Appearance.model_validate(row.value)


def save_appearance(session: Session, appearance: Appearance) -> Appearance:
    value = appearance.model_dump(mode="json")
    row = session.get(Setting, APPEARANCE_KEY)
    if row is None:
        session.add(Setting(key=APPEARANCE_KEY, value=value))
    else:
        row.value = value
    session.commit()
    return appearance

"""Plausibilitätsregeln für genealogische Daten.

Grundsatz (siehe docs/design.md): Harte Fehler nur bei echten Unmöglichkeiten (Zyklen).
Alles nur Unplausible wird als Warnung gemeldet – ein fehlerhafter Kirchenbucheintrag
soll sich zunächst so erfassen lassen, wie er dasteht.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from stammbaum.domain.fuzzy_date import YEAR_KEY, FuzzyDate, definitely_before

MIN_PARENT_AGE_YEARS = 12


@dataclass(frozen=True)
class PlausibilityWarning:
    code: str
    message: str


def check_life_dates(birth: FuzzyDate | None, death: FuzzyDate | None) -> list[PlausibilityWarning]:
    """Warnt, wenn der Tod sicher vor der Geburt liegt."""
    if birth is not None and death is not None and definitely_before(death, birth):
        return [
            PlausibilityWarning("death_before_birth", "Das Sterbedatum liegt vor dem Geburtsdatum.")
        ]
    return []


def check_parent_child(
    parent_birth: FuzzyDate | None,
    child_birth: FuzzyDate | None,
    parent_label: str = "Elternteil",
    child_label: str = "Kind",
) -> list[PlausibilityWarning]:
    """Warnt, wenn das Elternteil bei der Geburt des Kindes sicher jünger als 12 Jahre war."""
    if parent_birth is None or child_birth is None:
        return []
    parent_earliest = parent_birth.earliest_key()
    child_latest = child_birth.latest_key()
    if parent_earliest is None or child_latest is None:
        return []  # offene Zeitspanne → keine sichere Aussage möglich
    if child_latest < parent_earliest + MIN_PARENT_AGE_YEARS * YEAR_KEY:
        return [
            PlausibilityWarning(
                "parent_too_young",
                f"{parent_label} wäre bei der Geburt von {child_label} "
                f"jünger als {MIN_PARENT_AGE_YEARS} Jahre.",
            )
        ]
    return []


def would_create_cycle(
    child_id: int,
    parent_ids: Iterable[int],
    parents_of: Callable[[int], Iterable[int]],
) -> bool:
    """Prüft, ob child_id ein (künftiges) Elternteil selbst oder dessen Vorfahre ist.

    Dann würde die Person zu ihrem eigenen Vorfahren – das ist unmöglich.
    Durchläuft die Vorfahren aller künftigen Eltern (Tiefensuche).
    """
    stack = list(parent_ids)
    seen: set[int] = set()
    while stack:
        current = stack.pop()
        if current == child_id:
            return True
        if current in seen:
            continue
        seen.add(current)
        stack.extend(parents_of(current))
    return False

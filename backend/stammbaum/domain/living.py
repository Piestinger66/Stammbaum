"""Wer gilt als lebend? Grundlage für den Datenschutz-Filter beim Export (Plan 9).

Die Regel ist bewusst vorsichtig: Im Zweifel gilt eine Person als lebend und wird geschützt.
"""

from __future__ import annotations

from datetime import date
from typing import Protocol

from stammbaum.domain.fuzzy_date import YEAR_KEY, FuzzyDate

LIVING_YEARS = 100
"""Wer vor mehr als so vielen Jahren geboren ist, gilt als verstorben.

Übliche Konvention (u. a. Ancestry); Gramps nimmt 110 Jahre.
"""


class LivingFacts(Protocol):
    deceased: bool
    birth_date: FuzzyDate | None
    death_date: FuzzyDate | None


def is_living(person: LivingFacts, today: date) -> bool:
    """True, wenn die Person nach den vorhandenen Angaben noch leben könnte."""
    if person.deceased or person.death_date is not None:
        return False
    if person.birth_date is None:
        return True
    # Spätester möglicher Geburtstag: "um 1925" reicht bis 1930, "nach 1800" ist offen (None).
    latest = person.birth_date.latest_key()
    if latest is None:
        return True
    # Direkt als Schlüssel gerechnet: Ein 29. Februar in einem Nicht-Schaltjahr ergibt einen
    # Schlüssel zwischen dem 28.02. und dem 01.03. – für den Vergleich genau richtig.
    cutoff = (today.year - LIVING_YEARS) * YEAR_KEY + today.month * 100 + today.day
    return latest >= cutoff

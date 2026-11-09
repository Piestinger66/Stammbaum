"""Unscharfe Datumsangaben für genealogische Daten.

Ein FuzzyDate besteht aus einem Qualifier (exakt, um, vor, nach, zwischen) und einem oder
zwei Teildaten (PartialDate). Ein Teildatum kann nur ein Jahr, Jahr + Monat oder ein
vollständiges Datum enthalten.

Für Vergleiche werden Daten als ganze Zahl im Format JJJJMMTT kodiert ("Schlüssel").
Unvollständige Daten werden so zu Zeitspannen: "1890" entspricht 18900101 bis 18901231.
"""

from __future__ import annotations

import calendar
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

YEAR_KEY = 10_000
"""Ein Jahr im Schlüsselformat JJJJMMTT – eine Addition verschiebt um genau ein Jahr."""

ABOUT_TOLERANCE_YEARS = 5
"""Wie weit "um 1890" in jede Richtung ausgelegt wird (für Plausibilitätsprüfungen)."""


class Qualifier(StrEnum):
    EXACT = "exact"
    ABOUT = "about"
    BEFORE = "before"
    AFTER = "after"
    BETWEEN = "between"


class PartialDate(BaseModel):
    """Ein Datum, bei dem Monat und Tag fehlen dürfen."""

    model_config = ConfigDict(frozen=True)

    year: int = Field(ge=1, le=9999)
    month: int | None = Field(default=None, ge=1, le=12)
    day: int | None = Field(default=None, ge=1, le=31)

    @model_validator(mode="after")
    def _check_day(self) -> PartialDate:
        if self.day is None:
            return self
        if self.month is None:
            raise ValueError("Ein Tag ist nur zusammen mit einem Monat erlaubt.")
        last_day = calendar.monthrange(self.year, self.month)[1]
        if self.day > last_day:
            raise ValueError(f"Den {self.day}.{self.month}.{self.year} gibt es nicht.")
        return self

    def earliest_key(self) -> int:
        """Frühester möglicher Tag als Schlüssel."""
        return self.year * YEAR_KEY + (self.month or 1) * 100 + (self.day or 1)

    def latest_key(self) -> int:
        """Spätester möglicher Tag als Schlüssel."""
        month = self.month or 12
        day = self.day or calendar.monthrange(self.year, month)[1]
        return self.year * YEAR_KEY + month * 100 + day


class FuzzyDate(BaseModel):
    """Genealogisches Datum mit Unschärfe, z. B. "um 1890" oder "zwischen 1918 und 1921"."""

    model_config = ConfigDict(frozen=True)

    qualifier: Qualifier = Qualifier.EXACT
    date1: PartialDate
    date2: PartialDate | None = None

    @model_validator(mode="after")
    def _check_second_date(self) -> FuzzyDate:
        if self.qualifier is Qualifier.BETWEEN:
            if self.date2 is None:
                raise ValueError("'zwischen' erfordert ein zweites Datum.")
            if self.date2.latest_key() < self.date1.earliest_key():
                raise ValueError("Das zweite Datum liegt vor dem ersten.")
        elif self.date2 is not None:
            raise ValueError("Ein zweites Datum ist nur bei 'zwischen' erlaubt.")
        return self

    def sort_key(self) -> int:
        """Schlüssel zum Sortieren – bewusst einfach: frühester Tag des ersten Datums."""
        return self.date1.earliest_key()

    def earliest_key(self) -> int | None:
        """Frühester plausibler Tag; None = nach vorn offen ("vor 1920")."""
        match self.qualifier:
            case Qualifier.BEFORE:
                return None
            case Qualifier.AFTER:
                return self.date1.latest_key()
            case Qualifier.ABOUT:
                return self.date1.earliest_key() - ABOUT_TOLERANCE_YEARS * YEAR_KEY
            case _:
                return self.date1.earliest_key()

    def latest_key(self) -> int | None:
        """Spätester plausibler Tag; None = nach hinten offen ("nach 1924")."""
        match self.qualifier:
            case Qualifier.AFTER:
                return None
            case Qualifier.BEFORE:
                return self.date1.earliest_key()
            case Qualifier.ABOUT:
                return self.date1.latest_key() + ABOUT_TOLERANCE_YEARS * YEAR_KEY
            case Qualifier.BETWEEN:
                assert self.date2 is not None  # durch den Validator garantiert
                return self.date2.latest_key()
            case _:
                return self.date1.latest_key()


def definitely_before(a: FuzzyDate, b: FuzzyDate) -> bool:
    """True nur, wenn a sicher vor b liegt – egal, wie die Unschärfe aufgelöst wird."""
    a_latest = a.latest_key()
    b_earliest = b.earliest_key()
    return a_latest is not None and b_earliest is not None and a_latest < b_earliest

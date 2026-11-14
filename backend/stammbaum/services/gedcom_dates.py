"""GEDCOM-Datum ↔ FuzzyDate (z. B. "ABT 1890", "12 MAR 1890", "BET 1918 AND 1921").

Schreiben für den Export, Lesen für den Import (Plan 12, Schritt 3) – an einer Stelle, damit die
Rundreise stimmt. Beim Lesen großzügig: Kleinbuchstaben, überzählige Leerzeichen, deutsche
Monatskürzel, "12.03.1890", "CA"/"CIRCA", Doppeljahre ("1750/51" → 1751). Was sich nicht
sicher übersetzen lässt (Datumsphrase, anderer Kalender, unmögliches Datum), ergibt None – der
Import übernimmt dann den Originaltext in die Anmerkungen.
"""

import re

from pydantic import ValidationError

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")

PREFIXES = {
    Qualifier.EXACT: "",
    Qualifier.ABOUT: "ABT ",
    Qualifier.BEFORE: "BEF ",
    Qualifier.AFTER: "AFT ",
}


def _format_partial(date: PartialDate) -> str:
    parts: list[str] = []
    if date.day is not None:
        parts.append(str(date.day))
    if date.month is not None:
        parts.append(MONTHS[date.month - 1])
    parts.append(str(date.year))
    return " ".join(parts)


def format_gedcom_date(date: FuzzyDate) -> str:
    if date.qualifier is Qualifier.BETWEEN:
        assert date.date2 is not None  # durch FuzzyDate-Validator garantiert
        return f"BET {_format_partial(date.date1)} AND {_format_partial(date.date2)}"
    return PREFIXES[date.qualifier] + _format_partial(date.date1)


# --- Lesen -----------------------------------------------------------------------------------

_MONTH_NUMBER = {name: i for i, name in enumerate(MONTHS, start=1)} | {
    # deutsche Kürzel, die manche Programme schreiben
    "MÄR": 3, "MRZ": 3, "MAE": 3, "MAI": 5, "OKT": 10, "DEZ": 12,
}  # fmt: skip
_ABOUT = {"ABT", "CAL", "EST", "CA", "CA.", "CIRCA", "UM"}
_YEAR = r"(\d{1,4})(?:/(\d{1,2}))?"
_PARTIAL = re.compile(rf"^(?:(?:(\d{{1,2}}) )?([A-ZÄ.]{{3,4}}) )?{_YEAR}$")
_NUMERIC = re.compile(rf"^(?:(?:(\d{{1,2}})\.)?(\d{{1,2}})\.){_YEAR}$")


def _year(text: str, dual: str | None) -> int:
    year = int(text)
    if dual is None:
        return year
    # Doppeljahr "1750/51": neuer Stil = das zweite Jahr
    width = len(dual)
    return (
        (year // 10**width) * 10**width
        + int(dual)
        + (10**width if int(dual) < year % 10**width else 0)
    )


def _parse_partial(text: str) -> PartialDate | None:
    text = re.sub(r" ?A\.?D\.?$", "", text)  # "23 AD" = nach Christus (v. Chr. geht nicht)
    # GEDCOM 7.0 nennt den Kalender als Wort; nur gregorianisch passt in unser Datum. JULIAN,
    # HEBREW, FRENCH_R, Erweiterungen und BCE bleiben unlesbar (→ Originaltext in Anmerkungen).
    text = text.removeprefix("GREGORIAN ")
    match = _PARTIAL.match(text)
    if match:
        day, month_name, year, dual = match.groups()
        month = None
        if month_name is not None:
            month = _MONTH_NUMBER.get(month_name.rstrip("."))
            if month is None:
                return None
        values = (int(day) if day else None, month, _year(year, dual))
    else:
        match = _NUMERIC.match(text)
        if match is None:
            return None
        day, month_text, year, dual = match.groups()
        values = (int(day) if day else None, int(month_text), _year(year, dual))
    day_value, month_value, year_value = values
    try:
        return PartialDate(year=year_value, month=month_value, day=day_value)
    except ValidationError:
        return None


def parse_gedcom_date(text: str) -> FuzzyDate | None:
    value = " ".join(text.upper().split())
    if value.startswith("@#DGREGORIAN@"):
        value = value[len("@#DGREGORIAN@") :].strip()
    if not value or value.startswith(("@#", "(")):
        return None  # leer, anderer Kalender oder reine Datumsphrase
    if value.startswith("INT "):
        value = value[4:].split("(", 1)[0].strip()  # interpretiertes Datum + Erklärung

    try:
        if match := re.fullmatch(r"(?:BET|FROM) (.+) (?:AND|TO) (.+)", value):
            first, second = _parse_partial(match.group(1)), _parse_partial(match.group(2))
            if first is None or second is None:
                return None
            return FuzzyDate(qualifier=Qualifier.BETWEEN, date1=first, date2=second)
        head, _, rest = value.partition(" ")
        head = head.rstrip(".")  # "abt." / "bef." mit Punkt (MyHeritage)
        qualifier = {
            "BEF": Qualifier.BEFORE,
            "TO": Qualifier.BEFORE,
            "AFT": Qualifier.AFTER,
            "FROM": Qualifier.AFTER,
        }.get(head)
        if qualifier is None and head in _ABOUT:
            qualifier = Qualifier.ABOUT
        if qualifier is None:
            qualifier, rest = Qualifier.EXACT, value
        partial = _parse_partial(rest)
        return None if partial is None else FuzzyDate(qualifier=qualifier, date1=partial)
    except ValidationError:
        return None  # z. B. "zwischen" verkehrt herum


# --- Anzeige auf Deutsch (für Anmerkungen beim Import) – wie frontend/src/lib/format.ts --------


def _german_partial(date: PartialDate) -> str:
    if date.day is not None and date.month is not None:
        return f"{date.day:02d}.{date.month:02d}.{date.year}"
    if date.month is not None:
        return f"{date.month:02d}.{date.year}"
    return str(date.year)


def format_german_date(date: FuzzyDate) -> str:
    first = _german_partial(date.date1)
    if date.qualifier is Qualifier.BETWEEN:
        second = "?" if date.date2 is None else _german_partial(date.date2)
        return f"zwischen {first} und {second}"
    prefix = {Qualifier.ABOUT: "um ", Qualifier.BEFORE: "vor ", Qualifier.AFTER: "nach "}
    return prefix.get(date.qualifier, "") + first

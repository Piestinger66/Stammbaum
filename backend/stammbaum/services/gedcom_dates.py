"""Formatierung von FuzzyDate im GEDCOM-Datumsformat (z. B. "ABT 1890", "12 MAR 1890")."""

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

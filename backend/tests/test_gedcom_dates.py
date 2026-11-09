import pytest

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.gedcom_dates import format_gedcom_date


@pytest.mark.parametrize(
    ("qualifier", "date1", "date2", "expected"),
    [
        ("exact", (1890, 3, 12), None, "12 MAR 1890"),
        ("exact", (1890, 3, None), None, "MAR 1890"),
        ("exact", (1890, None, None), None, "1890"),
        ("about", (1890, None, None), None, "ABT 1890"),
        ("before", (1920, None, None), None, "BEF 1920"),
        ("after", (1924, None, None), None, "AFT 1924"),
        ("between", (1918, None, None), (1921, None, None), "BET 1918 AND 1921"),
    ],
)
def test_format_gedcom_date(qualifier, date1, date2, expected):
    def partial(parts):
        year, month, day = parts
        return PartialDate(year=year, month=month, day=day)

    date = FuzzyDate(
        qualifier=qualifier, date1=partial(date1), date2=partial(date2) if date2 else None
    )
    assert format_gedcom_date(date) == expected

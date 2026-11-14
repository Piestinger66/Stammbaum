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


# --- Lesen (Plan 12, Schritt 3) --------------------------------------------------------------

from stammbaum.services.gedcom_dates import parse_gedcom_date  # noqa: E402


def fd(qualifier, date1, date2=None):
    def partial(parts):
        year, month, day = (*parts, None, None)[:3]
        return PartialDate(year=year, month=month, day=day)

    return FuzzyDate(
        qualifier=qualifier, date1=partial(date1), date2=partial(date2) if date2 else None
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12 MAR 1890", fd("exact", (1890, 3, 12))),
        ("MAR 1890", fd("exact", (1890, 3))),
        ("1890", fd("exact", (1890,))),
        ("ABT 1890", fd("about", (1890,))),
        ("CAL 1890", fd("about", (1890,))),
        ("EST 1890", fd("about", (1890,))),
        ("BEF 1920", fd("before", (1920,))),
        ("AFT 1924", fd("after", (1924,))),
        ("BET 1918 AND 1921", fd("between", (1918,), (1921,))),
        ("FROM 1918 TO 1921", fd("between", (1918,), (1921,))),
        ("FROM 1918", fd("after", (1918,))),
        ("TO 1921", fd("before", (1921,))),
        ("INT 1890 (laut Kirchenbuch)", fd("exact", (1890,))),
        ("BET 3 JAN 1918 AND MAY 1921", fd("between", (1918, 1, 3), (1921, 5))),
    ],
)
def test_parse_standard_forms(text, expected):
    assert parse_gedcom_date(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("  abt   1890 ", fd("about", (1890,))),  # Leerzeichen, Kleinbuchstaben
        ("@#DGREGORIAN@ 12 MAR 1890", fd("exact", (1890, 3, 12))),
        ("12 MÄR 1890", fd("exact", (1890, 3, 12))),  # deutsche Monatskürzel
        ("1 MAI 1890", fd("exact", (1890, 5, 1))),
        ("3 OKT 1890", fd("exact", (1890, 10, 3))),
        ("24 DEZ 1890", fd("exact", (1890, 12, 24))),
        ("12.03.1890", fd("exact", (1890, 3, 12))),  # nicht standardgemäß, aber verbreitet
        ("03.1890", fd("exact", (1890, 3))),
        ("ABT 12.03.1890", fd("about", (1890, 3, 12))),
        ("11 FEB 1750/51", fd("exact", (1751, 2, 11))),  # Doppeljahr → neuer Stil
        ("CA 1890", fd("about", (1890,))),
        ("CIRCA 1890", fd("about", (1890,))),
        ("abt. 1890", fd("about", (1890,))),  # Kürzel mit Punkt (MyHeritage)
        ("bef. 4 MAR 1304", fd("before", (1304, 3, 4))),
        ("AFT. 1464", fd("after", (1464,))),
        ("23 AD", fd("exact", (23,))),  # „nach Christus“
        ("ABT 412 A.D.", fd("about", (412,))),
        # GEDCOM 7.0: Kalender als Wort vor dem Datum (date.ged)
        ("GREGORIAN 1601", fd("exact", (1601,))),
        ("GREGORIAN 12 AUG 1401", fd("exact", (1401, 8, 12))),
        ("TO GREGORIAN DEC 1601", fd("before", (1601, 12))),
        ("FROM 1601 TO GREGORIAN 1650", fd("between", (1601,), (1650,))),
    ],
)
def test_parse_tolerant_forms(text, expected):
    assert parse_gedcom_date(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "",
        "(im Krieg)",  # Datumsphrase
        "@#DJULIAN@ 12 MAR 1690",  # anderer Kalender
        "@#DHEBREW@ 1 TSH 5600",
        "31 FEB 1890",  # gibt es nicht
        "BET 1921 AND 1918",  # verkehrt herum
        "44 B.C.",
        "irgendwann",
        "ABT",
        "13 XYZ 1890",
        # GEDCOM 7.0: andere Kalender, vor Christus, Erweiterungen → Originaltext in Anmerkungen
        "JULIAN 1401",
        "HEBREW 1 TVT 5758",
        "FRENCH_R VEND 3",
        "_UNKNOWN 1601",
        "1401 BCE",
        "GREGORIAN OCT 1601 BCE",
        "FROM 1601 TO JULIAN 1650",
    ],
)
def test_unreadable_dates_give_none(text):
    assert parse_gedcom_date(text) is None


@pytest.mark.parametrize(
    "date",
    [
        fd("exact", (1890, 3, 12)),
        fd("exact", (1890, 3)),
        fd("exact", (1890,)),
        fd("about", (1890,)),
        fd("before", (1920, 1)),
        fd("after", (1924, 12, 31)),
        fd("between", (1918,), (1921, 2)),
    ],
)
def test_round_trip(date):
    assert parse_gedcom_date(format_gedcom_date(date)) == date

"""Texte für die PDF-Berichte (Plan 22, Tranche A): Daten, Orte, Lebenszeilen, Namen."""

import pytest

from stammbaum.config import FONT_DIR
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier
from stammbaum.services.reports.text import (
    ancestor_generation,
    descendant_generation,
    display_name,
    event,
    fuzzy,
    life_line,
    place_text,
    safe_filename,
)


def _date(year: int, month: int | None = None, day: int | None = None, **kw) -> FuzzyDate:
    return FuzzyDate(date1=PartialDate(year=year, month=month, day=day), **kw)


@pytest.mark.parametrize(
    ("date", "expected"),
    [
        (_date(1890, 3, 12), "12. März 1890"),
        (_date(1890, 3), "März 1890"),
        (_date(1890), "1890"),
        (_date(1890, qualifier=Qualifier.ABOUT), "um 1890"),
        (_date(1900, qualifier=Qualifier.BEFORE), "vor 1900"),
        (_date(1900, 1, 1, qualifier=Qualifier.AFTER), "nach 1. Januar 1900"),
        (
            FuzzyDate(
                qualifier=Qualifier.BETWEEN,
                date1=PartialDate(year=1880),
                date2=PartialDate(year=1885, month=12),
            ),
            "zwischen 1880 und Dezember 1885",
        ),
    ],
)
def test_fuzzy(date, expected):
    assert fuzzy(date) == expected


def test_place_text():
    assert place_text("Wien") == "Wien"
    assert place_text("Wien", "St. Stephan") == "Wien (Kirchengemeinde St. Stephan)"
    assert place_text(None, "St. Stephan") is None
    assert place_text("  ") is None


def test_event():
    assert event("*", _date(1890, 3, 12), "Novi Sad") == "* 12. März 1890 in Novi Sad"
    assert event("†", _date(1960), None) == "† 1960"
    assert event("*", None, "Novi Sad") == "* in Novi Sad"
    assert event("*", None, None) is None


def test_life_line():
    line = life_line(_date(1890, 3, 12), "Novi Sad", _date(1960), "Wien")
    assert line == "* 12. März 1890 in Novi Sad, † 1960 in Wien"
    assert life_line(None, None, _date(1960), None) == "† 1960"
    assert life_line(None, None, None, None) == ""


def test_display_name():
    assert display_name("Dr.", "Karl", "Berger", "Lindner") == "Dr. Karl Berger (geb. Lindner)"
    assert display_name(None, "Karl", "Berger", None) == "Karl Berger"
    # Geburtsname gleich Nachname: kein Zusatz
    assert display_name(None, "Karl", "Berger", "Berger") == "Karl Berger"
    assert display_name(None, "", "", None) == "Unbenannt"
    assert display_name(None, "  Anna ", "", None) == "Anna"


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (1, "1. Generation – Proband"),
        (2, "2. Generation – Eltern"),
        (3, "3. Generation – Großeltern"),
        (4, "4. Generation – Urgroßeltern"),
        (6, "6. Generation – Urururgroßeltern"),
        (7, "7. Generation"),
    ],
)
def test_ancestor_generation(n, expected):
    assert ancestor_generation(n) == expected


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (1, "1. Generation – Proband"),
        (2, "2. Generation – Kinder"),
        (3, "3. Generation – Enkel"),
        (4, "4. Generation – Urenkel"),
        (6, "6. Generation – Urururenkel"),
        (7, "7. Generation"),
    ],
)
def test_descendant_generation(n, expected):
    assert descendant_generation(n) == expected


def test_safe_filename():
    assert safe_filename("Ahnenliste Dr. Karl Berger/..") == "Ahnenliste Dr Karl Berger.pdf"
    assert safe_filename("Personenblatt Jörg Ćosić") == "Personenblatt Jörg Ćosić.pdf"
    assert safe_filename("") == "Bericht.pdf"
    assert safe_filename("<>:|?*") == "Bericht.pdf"
    assert len(safe_filename("x" * 500)) == len("x" * 80 + ".pdf")


def test_safe_filename_is_linear_on_long_input():
    # Kein ReDoS / keine quadratische Laufzeit bei riesigen Namen (Checkliste Punkt 2)
    assert safe_filename("a." * 200_000).endswith(".pdf")


def test_fonts_are_shipped_with_license():
    for name in ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "NotoSans-Italic.ttf"):
        data = (FONT_DIR / name).read_bytes()
        assert data[:4] == b"\x00\x01\x00\x00"  # TrueType
    assert "SIL Open Font License" in (FONT_DIR / "OFL.txt").read_text(encoding="utf-8")

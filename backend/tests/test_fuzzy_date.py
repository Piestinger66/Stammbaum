import pytest
from pydantic import ValidationError

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier, definitely_before


def fd(qualifier="exact", year=1890, month=None, day=None, year2=None):
    """Hilfsfunktion für knappe Testdaten."""
    date2 = PartialDate(year=year2) if year2 is not None else None
    return FuzzyDate(
        qualifier=qualifier, date1=PartialDate(year=year, month=month, day=day), date2=date2
    )


class TestPartialDate:
    def test_year_only_spans_whole_year(self):
        d = PartialDate(year=1890)
        assert d.earliest_key() == 18900101
        assert d.latest_key() == 18901231

    def test_month_spans_whole_month_including_leap_day(self):
        d = PartialDate(year=1928, month=2)
        assert d.earliest_key() == 19280201
        assert d.latest_key() == 19280229

    def test_full_date_is_single_day(self):
        d = PartialDate(year=1919, month=5, day=2)
        assert d.earliest_key() == d.latest_key() == 19190502

    def test_day_without_month_is_rejected(self):
        with pytest.raises(ValidationError):
            PartialDate(year=1890, day=3)

    def test_non_existing_day_is_rejected(self):
        with pytest.raises(ValidationError):
            PartialDate(year=1927, month=2, day=29)


class TestFuzzyDate:
    def test_between_requires_second_date(self):
        with pytest.raises(ValidationError):
            fd("between", 1918)

    def test_second_date_only_allowed_for_between(self):
        with pytest.raises(ValidationError):
            fd("about", 1918, year2=1921)

    def test_between_rejects_reversed_range(self):
        with pytest.raises(ValidationError):
            fd("between", 1921, year2=1918)

    def test_exact_range(self):
        d = fd("exact", 1890)
        assert (d.earliest_key(), d.latest_key()) == (18900101, 18901231)

    def test_about_widens_range_by_tolerance(self):
        d = fd("about", 1890)
        assert (d.earliest_key(), d.latest_key()) == (18850101, 18951231)

    def test_before_has_open_start(self):
        d = fd("before", 1920)
        assert (d.earliest_key(), d.latest_key()) == (None, 19200101)

    def test_after_has_open_end(self):
        d = fd("after", 1924)
        assert (d.earliest_key(), d.latest_key()) == (19241231, None)

    def test_between_range(self):
        d = fd("between", 1918, year2=1921)
        assert (d.earliest_key(), d.latest_key()) == (19180101, 19211231)

    def test_sort_key_uses_first_date(self):
        assert fd("about", 1890).sort_key() == 18900101

    def test_qualifier_accepts_string(self):
        assert fd("about").qualifier is Qualifier.ABOUT

    def test_json_roundtrip(self):
        d = fd("between", 1918, year2=1921)
        assert FuzzyDate.model_validate(d.model_dump(mode="json")) == d


class TestDefinitelyBefore:
    def test_clearly_earlier(self):
        assert definitely_before(fd(year=1889), fd(year=1890))

    def test_overlapping_ranges_are_not_definite(self):
        # "1890" und "1. Mai 1890" überlappen – keine sichere Reihenfolge.
        assert not definitely_before(fd(year=1890), fd(year=1890, month=5, day=1))
        assert not definitely_before(fd(year=1890, month=5, day=1), fd(year=1890))

    def test_open_ranges_are_not_definite(self):
        assert not definitely_before(fd("after", 1880), fd(year=1890))
        assert not definitely_before(fd(year=1890), fd("before", 1880))

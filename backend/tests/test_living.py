from datetime import date
from types import SimpleNamespace

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.domain.living import is_living

TODAY = date(2026, 11, 13)


def person(birth=None, death=None, deceased=False):
    return SimpleNamespace(birth_date=birth, death_date=death, deceased=deceased)


def fd(year, month=None, day=None, qualifier="exact", year2=None):
    date2 = PartialDate(year=year2) if year2 is not None else None
    return FuzzyDate(
        qualifier=qualifier, date1=PartialDate(year=year, month=month, day=day), date2=date2
    )


def test_without_any_dates_counts_as_living():
    assert is_living(person(), TODAY)


def test_deceased_flag_without_dates():
    assert not is_living(person(deceased=True), TODAY)


def test_death_date_means_deceased():
    assert not is_living(person(death=fd(1990)), TODAY)
    assert not is_living(person(birth=fd(2000), death=fd(1950, qualifier="before")), TODAY)


def test_boundary_is_exactly_one_hundred_years():
    assert is_living(person(birth=fd(1926, 11, 13)), TODAY)
    assert not is_living(person(birth=fd(1926, 11, 12)), TODAY)


def test_year_only_uses_latest_possible_day():
    assert is_living(person(birth=fd(1926)), TODAY)  # bis 31.12.1926 möglich
    assert not is_living(person(birth=fd(1925)), TODAY)


def test_about_uses_tolerance():
    assert is_living(person(birth=fd(1925, qualifier="about")), TODAY)  # bis 1930
    assert not is_living(person(birth=fd(1915, qualifier="about")), TODAY)


def test_before_and_after():
    assert not is_living(person(birth=fd(1900, qualifier="before")), TODAY)
    assert is_living(person(birth=fd(1800, qualifier="after")), TODAY)  # nach hinten offen


def test_between_uses_second_date():
    assert is_living(person(birth=fd(1900, qualifier="between", year2=1930)), TODAY)
    assert not is_living(person(birth=fd(1900, qualifier="between", year2=1920)), TODAY)


def test_leap_day_today_does_not_fail():
    # 1900 war kein Schaltjahr – der 29.02.1900 existiert nicht.
    assert not is_living(person(birth=fd(1900, 2, 28)), date(2000, 2, 29))
    assert is_living(person(birth=fd(1900, 3, 1)), date(2000, 2, 29))

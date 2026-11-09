from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.domain.rules import check_life_dates, check_parent_child, would_create_cycle


def fd(year, qualifier="exact"):
    return FuzzyDate(qualifier=qualifier, date1=PartialDate(year=year))


class TestLifeDates:
    def test_death_before_birth_warns(self):
        warnings = check_life_dates(birth=fd(1900), death=fd(1899))
        assert [w.code for w in warnings] == ["death_before_birth"]

    def test_normal_life_is_fine(self):
        assert check_life_dates(birth=fd(1900), death=fd(1970)) == []

    def test_missing_dates_are_fine(self):
        assert check_life_dates(birth=None, death=fd(1970)) == []
        assert check_life_dates(birth=fd(1900), death=None) == []


class TestParentChild:
    def test_parent_younger_than_twelve_warns(self):
        warnings = check_parent_child(fd(1900), fd(1905), "Johann", "Karl")
        assert [w.code for w in warnings] == ["parent_too_young"]
        assert "Johann" in warnings[0].message and "Karl" in warnings[0].message

    def test_plausible_age_is_fine(self):
        assert check_parent_child(fd(1900), fd(1925)) == []

    def test_fuzzy_parent_date_gives_benefit_of_doubt(self):
        # "um 1900" kann bis 1895 zurückreichen → Geburt 1910 ist möglich.
        assert check_parent_child(fd(1900, "about"), fd(1910)) == []

    def test_child_before_parent_warns(self):
        assert check_parent_child(fd(1900), fd(1890, "before"))

    def test_open_child_date_is_fine(self):
        assert check_parent_child(fd(1900), fd(1905, "after")) == []

    def test_missing_dates_are_fine(self):
        assert check_parent_child(None, fd(1905)) == []


class TestCycle:
    # Stammbaum: 1 ist Elternteil von 2, 2 ist Elternteil von 3.
    PARENTS = {3: [2], 2: [1], 1: []}

    def parents_of(self, person_id):
        return self.PARENTS.get(person_id, [])

    def test_ancestor_as_child_is_cycle(self):
        # 1 als Kind von 3 → 1 wäre sein eigener Urenkel.
        assert would_create_cycle(child_id=1, parent_ids=[3], parents_of=self.parents_of)

    def test_self_as_child_is_cycle(self):
        assert would_create_cycle(child_id=2, parent_ids=[2], parents_of=self.parents_of)

    def test_unrelated_child_is_fine(self):
        assert not would_create_cycle(child_id=4, parent_ids=[3], parents_of=self.parents_of)

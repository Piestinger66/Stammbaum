"""Inhalt der Testfamilie (Plan 11, Schritt 2): Jeder Fall, den die App kennt, kommt vor.

Geprüft wird auf den GELADENEN Daten (nicht auf der JSON) – so zählt, was die App daraus macht.
"""

import json
from datetime import date

import pytest

from stammbaum.config import PROJECT_ROOT
from stammbaum.domain.fuzzy_date import Qualifier
from stammbaum.domain.living import is_living
from stammbaum.seed import load_seed
from stammbaum.services.families import list_families, parents_lookup
from stammbaum.services.persons import list_persons

SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"

# Die ersten 20 Personen sind seit Plan 2 die Grundlage vieler Tests (auch im Frontend) –
# sie dürfen sich nicht verschieben oder umbenannt werden.
ORIGINAL_PERSONS = [
    ("p01", "Johann"), ("p02", "Maria"), ("p03", "Friedrich"), ("p04", "Anna"),
    ("p05", "Karl"), ("p06", "Elisabeth"), ("p07", "Hedwig"), ("p08", "Rosa"),
    ("p09", "Ernst"), ("p10", "Helga"), ("p11", "Georg"), ("p12", "Thomas"),
    ("p13", "Sabine"), ("p14", "Ursula"), ("p15", "Peter"), ("p16", "Monika"),
    ("p17", "Klaus"), ("p18", "Julia"), ("p19", "Markus"), ("p20", "Lena"),
]  # fmt: skip


@pytest.fixture
def family(session):
    """Geladene Testfamilie: Personen nach Key, Familien, Eltern-Nachschlag."""
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    ids = load_seed(session, data)
    persons = {p.id: p for p in list_persons(session)}
    by_key = {key: persons[pid] for key, pid in ids.items()}
    return {
        "data": data,
        "by_key": by_key,
        "persons": list(persons.values()),
        "families": list_families(session),
        "parents_of": parents_lookup(session),
    }


def _partners(f):
    return {f.partner1_id, f.partner2_id} - {None}


def test_original_twenty_unchanged(family):
    head = [(p["key"], p["given_names"]) for p in family["data"]["persons"][:20]]
    assert head == ORIGINAL_PERSONS


def test_divorce_remarriage_and_half_siblings(family):
    klaus = family["by_key"]["p17"].id
    marriages = [f for f in family["families"] if klaus in _partners(f) and f.kind == "marriage"]
    assert len(marriages) == 2
    divorced = [f for f in marriages if f.end_date is not None]
    assert len(divorced) == 1
    # Halbgeschwister: je ein Kind aus beiden Ehen
    assert all(f.children for f in marriages)


def test_foster_child_with_unknown_sex(family):
    foster = [link for f in family["families"] for link in f.children if link.relation == "foster"]
    assert foster
    persons = {p.id: p for p in family["persons"]}
    assert any(persons[link.child_id].sex == "U" for link in foster)


def test_twins(family):
    persons = {p.id: p for p in family["persons"]}
    found = False
    for f in family["families"]:
        births = [persons[link.child_id].birth_date for link in f.children]
        exact = [b for b in births if b and b.qualifier == Qualifier.EXACT and b.date1.day]
        if len(exact) != len({(b.date1.year, b.date1.month, b.date1.day) for b in exact}):
            found = True
    assert found


def test_single_mother_and_unknown_parent(family):
    persons = {p.id: p for p in family["persons"]}
    single = [f for f in family["families"] if len(_partners(f)) == 1 and f.children]
    sexes = {persons[next(iter(_partners(f)))].sex for f in single}
    assert {"M", "F"} <= sexes  # alleinerziehender Vater (vorhanden) und Mutter (neu)


def test_same_sex_couple(family):
    persons = {p.id: p for p in family["persons"]}
    assert any(
        len(_partners(f)) == 2
        and persons[f.partner1_id].sex == persons[f.partner2_id].sex
        and f.kind == "partnership"
        for f in family["families"]
    )


def test_diverse_sex(family):
    assert any(p.sex == "X" for p in family["persons"])


def test_pedigree_collapse_cousins_married(family):
    """Ahnenschwund: Partner einer Familie haben einen gemeinsamen Großelternteil."""
    parents_of = family["parents_of"]

    def grandparents(pid):
        return {gp for parent in parents_of(pid) for gp in parents_of(parent)}

    assert any(
        len(_partners(f)) == 2 and grandparents(f.partner1_id) & grandparents(f.partner2_id)
        for f in family["families"]
    )


def test_deceased_without_date(family):
    assert any(p.deceased and p.death_date is None for p in family["persons"])


def test_living_persons_for_privacy_filter(family):
    living = [p for p in family["persons"] if is_living(p, date(2026, 11, 13))]
    assert len(living) >= 10


def test_all_kinds_of_fuzzy_dates(family):
    dates = [d for p in family["persons"] for d in (p.birth_date, p.death_date) if d is not None]
    assert {d.qualifier for d in dates} >= {
        Qualifier.EXACT,
        Qualifier.ABOUT,
        Qualifier.BEFORE,
        Qualifier.AFTER,
        Qualifier.BETWEEN,
    }
    exact = [d.date1 for d in dates if d.qualifier == Qualifier.EXACT]
    assert any(d.day for d in exact)  # Tag, Monat, Jahr
    assert any(d.month and not d.day for d in exact)  # Monat und Jahr
    assert any(not d.month for d in exact)  # nur Jahr


def test_five_generations(family):
    from functools import cache

    parents_of = family["parents_of"]

    @cache
    def generation(pid):
        return 1 + max((generation(p) for p in parents_of(pid)), default=0)

    assert max(generation(p.id) for p in family["persons"]) == 5

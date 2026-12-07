"""Ahnen- und Nachkommenliste (Plan 22, Tranche C)."""

import time
from datetime import date

import pytest
from sqlalchemy import text as sql

from stammbaum.db.models import Family, FamilyChild, Person, Place, place_key
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.reports.content import ReportOptions, ancestors, descendants
from stammbaum.services.reports.index import TreeIndex

TODAY = date(2026, 12, 7)


def year(y):
    return FuzzyDate(date1=PartialDate(year=y))


class Tree:
    """Kleiner Baum-Baukasten: Personen über Kurznamen, Familien mit Kindern."""

    def __init__(self, session):
        self.session = session
        self.p: dict[str, Person] = {}

    def person(self, key, sex="U", born=1800, **fields):
        person = Person(given_names=key, surname="X", sex=sex, birth_date=year(born), **fields)
        self.session.add(person)
        self.session.flush()
        self.p[key] = person
        return person

    def family(self, a, b, children, kind="marriage", relations=None, **fields):
        family = Family(
            partner1_id=self.p[a].id if a else None,
            partner2_id=self.p[b].id if b else None,
            kind=kind,
            **fields,
        )
        relations = relations or {}
        family.children = [
            FamilyChild(child_id=self.p[c].id, position=i, relation=relations.get(c, "birth"))
            for i, c in enumerate(children)
        ]
        self.session.add(family)
        self.session.flush()
        return family

    def id(self, key):
        return self.p[key].id


@pytest.fixture
def tree(session):
    return Tree(session)


def load(session, tmp_path, **options):
    return TreeIndex.load(session, tmp_path, ReportOptions(**options), today=TODAY, tree_name="T")


def numbered(report):
    return [(e.number, e.name) for s in report.sections for e in s.entries]


def entry(report, number):
    return next(e for s in report.sections for e in s.entries if e.number == number)


# --- Ahnenliste --------------------------------------------------------------------------------


@pytest.fixture
def pedigree(tree):
    """Proband mit Eltern und Großeltern; Mutter der Mutter fehlt."""
    for key, sex in [
        ("Kind", "M"),
        ("Vater", "M"),
        ("Mutter", "F"),
        ("VV", "M"),
        ("VM", "F"),
        ("MV", "M"),
    ]:
        tree.person(key, sex)
    # Mutter als Partner 1 eingetragen – Zuordnung über das Geschlecht
    tree.family("Mutter", "Vater", ["Kind"], marriage_date=year(1850))
    tree.family("VV", "VM", ["Vater"])
    tree.family("MV", None, ["Mutter"])
    tree.session.commit()
    return tree


def test_kekule_numbers_and_generations(session, tmp_path, pedigree):
    report = ancestors(load(session, tmp_path), pedigree.id("Kind"))
    assert report.title == "Ahnenliste von Kind X"
    assert report.filename == "Ahnenliste Kind X.pdf"
    assert [s.heading for s in report.sections] == [
        "1. Generation – Proband",
        "2. Generation – Eltern",
        "3. Generation – Großeltern",
    ]
    assert numbered(report) == [
        ("1", "Kind X"),
        ("2", "Vater X"),
        ("3", "Mutter X"),
        ("4", "VV X"),
        ("5", "VM X"),
        ("6", "MV X"),
    ]
    assert report.summary == "3 Generationen, 6 Personen"
    assert report.empty_hint is None


def test_marriage_of_parents_at_father(session, tmp_path, pedigree):
    report = ancestors(load(session, tmp_path), pedigree.id("Kind"))
    assert [line.text for line in entry(report, "2").partners] == ["⚭ 1850"]
    assert entry(report, "3").partners == []
    # Ehe ohne Datum, Ort und Ende: in der Ahnenliste keine eigene Zeile
    assert entry(report, "6").partners == []


def test_missing_mother_leaves_gaps(session, tmp_path, tree):
    tree.person("Kind")
    tree.person("Vater", "M")
    tree.person("VV", "M")
    tree.person("VM", "F")
    tree.family("Vater", None, ["Kind"])
    tree.family("VV", "VM", ["Vater"])
    tree.session.commit()
    numbers = [n for n, _ in numbered(ancestors(load(session, tmp_path), tree.id("Kind")))]
    assert numbers == ["1", "2", "4", "5"]


def test_generation_limit(session, tmp_path, pedigree):
    report = ancestors(load(session, tmp_path, generations=2), pedigree.id("Kind"))
    assert [n for n, _ in numbered(report)] == ["1", "2", "3"]
    assert report.summary == "2 Generationen, 3 Personen"


def test_no_ancestors(session, tmp_path, tree):
    tree.person("Kind")
    tree.session.commit()
    report = ancestors(load(session, tmp_path), tree.id("Kind"))
    assert report.empty_hint == "Keine Vorfahren eingetragen."
    assert numbered(report) == [("1", "Kind X")]
    assert report.summary == "1 Generation, 1 Person"


def test_pedigree_collapse(session, tmp_path, tree):
    """Cousin und Cousine heiraten: gemeinsame Großeltern erscheinen zweimal."""
    for key, sex in [
        ("Kind", "M"),
        ("Vater", "M"),
        ("Mutter", "F"),
        ("Opa", "M"),
        ("Oma", "F"),
        ("Tante", "F"),
        ("Onkel", "M"),
        ("Angeh", "F"),
        ("Angeh2", "M"),
        ("Uropa", "M"),
    ]:
        tree.person(key, sex)
    tree.family("Vater", "Mutter", ["Kind"])
    tree.family("Opa", "Oma", ["Onkel", "Tante"])
    tree.family("Onkel", "Angeh", ["Vater"])  # Vater ist Sohn des Onkels
    tree.family("Angeh2", "Tante", ["Mutter"])  # Mutter ist Tochter der Tante
    tree.family("Uropa", None, ["Opa"])
    tree.session.commit()
    report = ancestors(load(session, tmp_path), tree.id("Kind"))
    rows = numbered(report)
    # 8/9 = Opa/Oma über den Vater; 14/15 = dieselben über die Mutter
    assert ("8", "Opa X") in rows and ("14", "Opa X") in rows
    assert entry(report, "14").see == "siehe Nr. 8"
    assert entry(report, "14").lines == [] and entry(report, "14").photo is None
    assert entry(report, "15").see == "siehe Nr. 9"
    # Uropa nur einmal (hinter Nr. 8 als 16), nicht noch einmal hinter Nr. 14 (als 28)
    assert [n for n, name in rows if name == "Uropa X"] == ["16"]
    assert report.summary == "5 Generationen, 10 Personen"


def test_adoptive_family_only_if_no_birth_family(session, tmp_path, tree):
    for key, sex in [("Kind", "M"), ("Adoptiv", "M"), ("Vater", "M")]:
        tree.person(key, sex)
    tree.family("Adoptiv", None, ["Kind"], relations={"Kind": "adopted"})
    tree.family("Vater", None, ["Kind"])
    tree.session.commit()
    rows = numbered(ancestors(load(session, tmp_path), tree.id("Kind")))
    assert rows == [("1", "Kind X"), ("2", "Vater X")]


def test_anonymized_ancestor_keeps_relationship(session, tmp_path, tree):
    tree.person("Kind", born=2010)
    tree.person("Vater", "M", born=1980)
    tree.person("Opa", "M", born=1900, deceased=True)
    tree.family("Vater", None, ["Kind"])
    tree.family("Opa", None, ["Vater"])
    tree.session.commit()
    report = ancestors(load(session, tmp_path, anonymize_living=True), tree.id("Kind"))
    assert numbered(report) == [("1", "Lebende Person"), ("2", "Lebende Person"), ("4", "Opa X")]
    assert report.title == "Ahnenliste von Lebende Person"


# --- Nachkommenliste ---------------------------------------------------------------------------


@pytest.fixture
def offspring(tree):
    """Stamm mit zwei Familien; Kinder über beide Familien fortlaufend gezählt."""
    tree.person("Stamm", "M", born=1880)
    tree.person("Frau1", "F", born=1885, deceased=True, death_date=year(1910))
    tree.person("Frau2", "F", born=1890)
    tree.person("Lindner", "M", born=1890, death_date=year(1960))
    for key in ("A", "B", "C", "A1", "A2", "B1"):
        tree.person(key)
    wien = Place(name="Wien", name_key=place_key("Wien"))
    tree.family("Stamm", "Frau1", ["A", "B"], marriage_date=year(1905), marriage_place_ref=wien)
    tree.family("Stamm", "Frau2", ["C"], kind="partnership")
    tree.family("A", "Lindner", ["A1", "A2"], marriage_date=year(1912), marriage_place_ref=wien)
    tree.family("B", None, ["B1"], kind="unknown")
    tree.session.commit()
    return tree


def test_daboville_numbers_and_indent(session, tmp_path, offspring):
    report = descendants(load(session, tmp_path), offspring.id("Stamm"))
    assert report.title == "Nachkommenliste von Stamm X"
    assert report.filename == "Nachkommenliste Stamm X.pdf"
    rows = [(e.number, e.name, e.indent) for s in report.sections for e in s.entries]
    assert rows == [
        ("1", "Stamm X", 0),
        ("1.1", "A X", 1),
        ("1.1.1", "A1 X", 2),
        ("1.1.2", "A2 X", 2),
        ("1.2", "B X", 1),
        ("1.2.1", "B1 X", 2),
        ("1.3", "C X", 1),
    ]
    assert report.summary == "3 Generationen, 7 Personen"
    assert report.empty_hint is None


def test_partner_lines(session, tmp_path, offspring):
    report = descendants(load(session, tmp_path), offspring.id("Stamm"))
    assert [line.text for line in entry(report, "1").partners] == [
        "⚭ 1905 in Wien mit Frau1 X (* 1885, † 1910)",
        "Partnerschaft mit Frau2 X (* 1890)",
    ]
    assert [line.text for line in entry(report, "1.1").partners] == [
        "⚭ 1912 in Wien mit Lindner X (* 1890, † 1960)"
    ]
    assert entry(report, "1.2").partners == []  # Verbindung ohne Partner und Daten


def test_partner_line_without_data_and_with_end(session, tmp_path, tree):
    tree.person("Stamm", "M")
    tree.person("Frau", "F")
    tree.family("Stamm", "Frau", [], end_date=year(1930))
    tree.session.commit()
    report = descendants(load(session, tmp_path), tree.id("Stamm"))
    assert [line.text for line in entry(report, "1").partners] == [
        "⚭ mit Frau X (* 1800), geschieden 1930"
    ]


def test_living_partner_is_anonymized(session, tmp_path, tree):
    tree.person("Stamm", "M", born=1900, deceased=True)
    tree.person("Frau", "F", born=1990)
    tree.family("Stamm", "Frau", [], marriage_date=year(2015), end_date=year(2020))
    tree.session.commit()
    report = descendants(load(session, tmp_path, anonymize_living=True), tree.id("Stamm"))
    assert [line.text for line in entry(report, "1").partners] == ["⚭ mit Lebende Person"]


def test_living_without_partner_has_no_partner_line(session, tmp_path, tree):
    tree.person("Stamm", born=1900, deceased=True)
    tree.person("Kind", born=1990)
    tree.person("Enkel", born=2015)
    tree.family("Stamm", None, ["Kind"])
    tree.family("Kind", None, ["Enkel"], kind="unknown")
    tree.session.commit()
    report = descendants(load(session, tmp_path, anonymize_living=True), tree.id("Stamm"))
    assert entry(report, "1.1").partners == []


def test_descendant_reached_twice(session, tmp_path, tree):
    """Enkel aus zwei Linien heiraten: ihr Kind erscheint unter beiden Eltern."""
    for key in ("Stamm", "A", "B", "A1", "B1", "Ur"):
        tree.person(key)
    tree.family("Stamm", None, ["A", "B"])
    tree.family("A", None, ["A1"])
    tree.family("B", None, ["B1"])
    tree.family("A1", "B1", ["Ur"])
    tree.session.commit()
    report = descendants(load(session, tmp_path), tree.id("Stamm"))
    assert entry(report, "1.1.1.1").name == "Ur X"
    second = entry(report, "1.2.1.1")
    assert second.see == "siehe Nr. 1.1.1.1"
    assert second.lines == [] and second.partners == []
    assert report.summary == "4 Generationen, 6 Personen"


def test_child_in_two_families_of_same_parent_counted_once(session, tmp_path, tree):
    for key in ("Stamm", "F1", "F2", "K"):
        tree.person(key)
    tree.family("Stamm", "F1", ["K"])
    tree.family("Stamm", "F2", ["K"], relations={"K": "foster"})
    tree.session.commit()
    rows = numbered(descendants(load(session, tmp_path), tree.id("Stamm")))
    assert rows == [("1", "Stamm X"), ("1.1", "K X")]


def test_adopted_child_marked(session, tmp_path, tree):
    for key in ("Stamm", "K"):
        tree.person(key)
    tree.family("Stamm", None, ["K"], relations={"K": "adopted"})
    tree.session.commit()
    report = descendants(load(session, tmp_path), tree.id("Stamm"))
    assert entry(report, "1.1").name == "K X (adoptiert)"


def test_descendant_generation_limit_and_empty(session, tmp_path, offspring):
    report = descendants(load(session, tmp_path, generations=1), offspring.id("Stamm"))
    assert numbered(report) == [("1", "Stamm X")]
    assert report.summary == "1 Generation, 1 Person"
    leaf = descendants(load(session, tmp_path), offspring.id("C"))
    assert leaf.empty_hint == "Keine Nachkommen eingetragen."
    report = descendants(load(session, tmp_path, generations=2), offspring.id("Stamm"))
    assert [n for n, _ in numbered(report)] == ["1", "1.1", "1.2", "1.3"]


def test_unknown_person_in_lists(session, tmp_path):
    with pytest.raises(LookupError):
        ancestors(load(session, tmp_path), 999)
    with pytest.raises(LookupError):
        descendants(load(session, tmp_path), 999)


# --- Last und Kreise -----------------------------------------------------------------------


def test_large_tree_is_fast(session, tmp_path):
    """2.000 Personen: Nachkommen über 10 Generationen plus lange Ahnenkette (977 Glieder)."""
    persons = [Person(given_names=f"P{i}", surname="X", sex="M") for i in range(2000)]
    session.add_all(persons)
    session.flush()
    families = []
    # Nachkommen: binärer Baum über 1.023 Personen (10 Generationen)
    for parent in range(511):
        family = Family(partner1_id=persons[parent].id, kind="marriage")
        family.children = [
            FamilyChild(child_id=persons[2 * parent + k].id, position=k - 1) for k in (1, 2)
        ]
        families.append(family)
    # Ahnenkette: Person 1023 ← 1024 ← … ← 1999
    for i in range(1023, 1999):
        family = Family(partner1_id=persons[i + 1].id, kind="marriage")
        family.children = [FamilyChild(child_id=persons[i].id)]
        families.append(family)
    session.add_all(families)
    session.commit()
    start = time.perf_counter()
    down = descendants(load(session, tmp_path), persons[0].id)
    up = ancestors(load(session, tmp_path), persons[1023].id)
    assert time.perf_counter() - start < 2
    assert down.summary == "10 Generationen, 1023 Personen"
    assert up.summary == "99 Generationen, 99 Personen"  # „alle“ endet bei 99


def test_cycle_in_data_terminates(session, tmp_path, tree):
    """Fehlerhafter Import: der Enkel ist zugleich Vater des Stammvaters."""
    for key in ("Stamm", "Sohn", "Enkel"):
        tree.person(key, "M")
    tree.family("Stamm", None, ["Sohn"])
    tree.family("Sohn", None, ["Enkel"])
    loop = tree.family("Enkel", None, [])
    tree.session.commit()
    # direkt per SQL – die Dienste würden einen Kreis ablehnen
    session.execute(
        sql(
            "INSERT INTO family_child (family_id, child_id, relation, position)"
            " VALUES (:f, :c, 'birth', 0)"
        ),
        {"f": loop.id, "c": tree.id("Stamm")},
    )
    session.commit()
    session.expire_all()
    down = descendants(load(session, tmp_path), tree.id("Stamm"))
    assert [(e.number, e.see) for s in down.sections for e in s.entries] == [
        ("1", None),
        ("1.1", None),
        ("1.1.1", None),
        ("1.1.1.1", "siehe Nr. 1"),
    ]
    up = ancestors(load(session, tmp_path), tree.id("Stamm"))
    assert [(e.number, e.see) for s in up.sections for e in s.entries] == [
        ("1", None),
        ("2", None),
        ("4", None),
        ("8", "siehe Nr. 1"),
    ]


def test_unlimited_lists_stop_at_99_generations(session, tmp_path):
    """Sicherheit: „alle Generationen“ heißt höchstens 99. Eine Kette aus einem fremden Import
    ließe sonst Kekule-Zahlen über Pythons Grenze für Zahl→Text wachsen (Absturz) und die
    d'Aboville-Nummern quadratisch (bei 16.000 Generationen 256 MB nur für Nummern)."""
    count = 150
    persons = [Person(given_names=f"P{i}", surname="X", sex="M") for i in range(count)]
    session.add_all(persons)
    session.flush()
    families = []
    for i in range(count - 1):  # P{i} ist Vater von P{i+1}
        family = Family(partner1_id=persons[i].id, kind="marriage")
        family.children = [FamilyChild(child_id=persons[i + 1].id)]
        families.append(family)
    session.add_all(families)
    session.commit()
    down = descendants(load(session, tmp_path), persons[0].id)
    up = ancestors(load(session, tmp_path), persons[-1].id)
    assert down.summary == "99 Generationen, 99 Personen"
    assert up.summary == "99 Generationen, 99 Personen"

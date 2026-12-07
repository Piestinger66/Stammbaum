"""Inhalt der Berichte (Plan 22, Tranche B): TreeIndex und Personenblatt."""

from datetime import date

import pytest

from stammbaum.db.models import (
    Citation,
    Family,
    FamilyChild,
    Person,
    Place,
    Source,
    place_key,
)
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.reports.content import ReportOptions, person_sheet
from stammbaum.services.reports.index import TreeIndex

TODAY = date(2026, 12, 7)
PHOTO = "1-0123abcd.jpg"


def year(y, month=None, day=None):
    return FuzzyDate(date1=PartialDate(year=y, month=month, day=day))


def place(name, parish=None):
    return Place(name=name, name_key=place_key(name), parish=parish)


def dead(given, surname, born, **fields):
    """Verstorbene Person (vor über 100 Jahren geboren)."""
    fields.setdefault("birth_date", year(born))
    return Person(given_names=given, surname=surname, **fields)


def alive(given, surname):
    return Person(given_names=given, surname=surname, birth_date=year(1990))


@pytest.fixture
def family_tree(session):
    """Karl mit Eltern, Halbschwester, zwei Ehen (Kinder, Adoptivkind, lebendes Kind)."""
    p = {}
    p["vater"] = dead("Josef", "Berger", 1850, deceased=True)
    p["mutter"] = dead("Anna", "Berger", 1855, birth_name="Huber", deceased=True)
    p["stief"] = dead("Rosa", "Maier", 1860, deceased=True)
    p["karl"] = dead(
        "Karl",
        "Berger",
        1890,
        title="Dr.",
        birth_date=year(1890, 3, 12),
        birth_place_ref=place("Novi Sad"),
        death_date=year(1960),
        death_place_ref=place("Wien", "St. Stephan"),
        occupation="Schmied",
        notes="Kam 1912 nach Wien.",
        photo_path=PHOTO,
    )
    p["bruder"] = dead("Franz", "Berger", 1888, deceased=True)
    p["halb"] = dead("Maria", "Berger", 1895, deceased=True)
    p["frau1"] = dead("Hanna", "Lindner", 1892, deceased=True)
    p["frau2"] = alive("Lena", "Gruber")
    p["kind1"] = dead("Otto", "Berger", 1913, deceased=True)
    p["adoptiv"] = dead("Paul", "Berger", 1915, deceased=True)
    p["lebend"] = alive("Mia", "Berger")
    session.add_all(p.values())
    session.flush()

    def fam(a, b, children=(), kind="marriage", **fields):
        f = Family(
            partner1_id=p[a].id if a else None,
            partner2_id=p[b].id if b else None,
            kind=kind,
            **fields,
        )
        f.children = [
            FamilyChild(child_id=p[c].id, relation=rel, position=i)
            for i, (c, rel) in enumerate(children)
        ]
        session.add(f)
        return f

    fams = {
        "eltern": fam("vater", "mutter", [("bruder", "birth"), ("karl", "birth")]),
        # Halbschwester aus zweiter Ehe des Vaters; Karl zusätzlich als Pflegekind eingetragen
        "zweite": fam("vater", "stief", [("halb", "birth"), ("karl", "foster")]),
        "ehe1": fam(
            "karl",
            "frau1",
            [("kind1", "birth"), ("adoptiv", "adopted")],
            marriage_date=year(1912),
            marriage_place_ref=place("Graz"),
            end_date=year(1930),
        ),
        "ehe2": fam(
            "karl", "frau2", [("lebend", "birth")], marriage_date=year(1935), kind="partnership"
        ),
    }
    session.commit()
    return p, fams


def load(session, tmp_path, **options):
    return TreeIndex.load(
        session, tmp_path, ReportOptions(**options), today=TODAY, tree_name="Familie Berger"
    )


def section(report, heading):
    return next(s for s in report.sections if s.heading == heading)


def texts(entry):
    return [line.text for line in entry.lines]


def test_life_data_section(session, tmp_path, family_tree):
    p, _ = family_tree
    report = person_sheet(load(session, tmp_path), p["karl"].id)
    assert report.title == "Personenblatt: Dr. Karl Berger"
    assert report.tree_name == "Familie Berger"
    assert report.filename == "Personenblatt Dr Karl Berger.pdf"
    (main,) = section(report, "Lebensdaten").entries
    assert main.person_id == p["karl"].id
    assert main.name == "Dr. Karl Berger"
    assert texts(main) == [
        "* 12. März 1890 in Novi Sad",
        "† 1960 in Wien (Kirchengemeinde St. Stephan)",
        "Beruf: Schmied",
    ]
    assert main.notes == "Kam 1912 nach Wien."


def test_empty_fields_make_no_lines(session, tmp_path):
    nobody = Person(given_names="Karl", surname="Berger")
    session.add(nobody)
    session.commit()
    report = person_sheet(load(session, tmp_path), nobody.id)
    (main,) = section(report, "Lebensdaten").entries
    assert main.lines == []
    assert main.notes is None
    assert [s.heading for s in report.sections] == ["Lebensdaten"]


def test_deceased_without_date(session, tmp_path):
    person = Person(given_names="Karl", surname="Berger", deceased=True)
    session.add(person)
    session.commit()
    (main,) = section(person_sheet(load(session, tmp_path), person.id), "Lebensdaten").entries
    assert texts(main) == ["† verstorben"]


def test_parents_siblings_partners_children(session, tmp_path, family_tree):
    p, _ = family_tree
    report = person_sheet(load(session, tmp_path), p["karl"].id)
    assert [s.heading for s in report.sections] == [
        "Lebensdaten",
        "Eltern",
        "Geschwister",
        "Partner und Kinder",
    ]
    parents = section(report, "Eltern").entries
    assert [e.name for e in parents] == [
        "Josef Berger",
        "Anna Berger (geb. Huber)",
        "Josef Berger",
        "Rosa Maier",
    ]
    assert texts(parents[0]) == ["* 1850"]
    assert texts(parents[3]) == ["Pflegeeltern", "* 1860"]
    # Halbschwester einmal, die Person selbst nicht
    assert [e.name for e in section(report, "Geschwister").entries] == [
        "Franz Berger",
        "Maria Berger",
    ]
    family = section(report, "Partner und Kinder").entries
    assert [(e.name, e.indent) for e in family] == [
        ("Hanna Lindner", 0),
        ("Otto Berger", 1),
        ("Paul Berger (adoptiert)", 1),
        ("Lena Gruber", 0),
        ("Mia Berger", 1),
    ]
    assert texts(parents[2]) == ["Pflegeeltern", "* 1850"]
    assert texts(family[0]) == ["⚭ 1912 in Graz", "geschieden 1930", "* 1892"]


def test_without_anonymizing_everything_is_complete(session, tmp_path, family_tree):
    p, _ = family_tree
    family = section(person_sheet(load(session, tmp_path), p["karl"].id), "Partner und Kinder")
    names = [e.name for e in family.entries]
    assert names[3:] == ["Lena Gruber", "Mia Berger"]
    assert texts(family.entries[3]) == ["Partnerschaft 1935", "* 1990"]
    assert texts(family.entries[4]) == ["* 1990"]


def test_anonymized_living_relatives(session, tmp_path, family_tree):
    p, _ = family_tree
    index = load(session, tmp_path, anonymize_living=True)
    family = section(person_sheet(index, p["karl"].id), "Partner und Kinder").entries
    lena, mia = family[3], family[4]
    assert (lena.name, lena.person_id) == ("Lebende Person", p["frau2"].id)
    assert texts(lena) == ["Partnerschaft"]  # Art bleibt, Datum entfällt
    assert mia.name == "Lebende Person"
    assert mia.lines == []
    assert mia.photo is None and mia.notes is None
    # Verstorbene bleiben vollständig
    assert texts(family[0])[0] == "⚭ 1912 in Graz"


def test_living_main_person_is_anonymized(session, tmp_path, family_tree):
    p, _ = family_tree
    report = person_sheet(load(session, tmp_path, anonymize_living=True), p["lebend"].id)
    assert report.title == "Personenblatt: Lebende Person"
    assert report.filename == "Personenblatt Lebende Person.pdf"
    (main,) = section(report, "Lebensdaten").entries
    assert main.lines == [] and main.name_refs == ()
    # Verwandtschaft bleibt sichtbar
    assert [e.name for e in section(report, "Eltern").entries] == [
        "Dr. Karl Berger",
        "Lebende Person",
    ]


def test_living_main_person_without_option_is_complete(session, tmp_path, family_tree):
    p, _ = family_tree
    report = person_sheet(load(session, tmp_path), p["lebend"].id)
    assert report.title == "Personenblatt: Mia Berger"


# --- Belege und Fußnoten ---------------------------------------------------------------------


@pytest.fixture
def cited(session, family_tree):
    p, fams = family_tree
    kirchenbuch = Source(
        title="Taufbuch Novi Sad", author="Pfarre", repository="Diözesanarchiv", call_number="TB 3"
    )
    zeitung = Source(title="Wiener Zeitung")
    session.add_all([kirchenbuch, zeitung])
    session.flush()

    def cite(source, fact, page=None, person=None, family=None, position=0):
        session.add(
            Citation(
                source_id=source.id,
                person_id=p[person].id if person else None,
                family_id=fams[family].id if family else None,
                fact=fact,
                page=page,
                position=position,
            )
        )

    cite(kirchenbuch, "birth", "S. 12", person="karl")
    cite(kirchenbuch, "general", "S. 12", person="karl", position=1)  # gleiche Fundstelle
    cite(zeitung, "death", "Nr. 4", person="karl")
    cite(zeitung, "occupation", person="karl")
    cite(zeitung, "marriage", "Heiratsanzeige", family="ehe1")
    cite(zeitung, "end", "Scheidung", family="ehe1")
    cite(zeitung, "marriage", "Lena", family="ehe2")  # Familie mit Lebender
    cite(zeitung, "birth", "Mia", person="lebend")
    session.commit()
    return p


def test_footnotes_numbered_and_deduplicated(session, tmp_path, cited):
    report = person_sheet(load(session, tmp_path), cited["karl"].id)
    (main,) = section(report, "Lebensdaten").entries
    assert main.name_refs == (1,)  # allgemein – dieselbe Quelle + Fundstelle wie die Geburt
    assert [line.refs for line in main.lines] == [(1,), (2,), (3,)]
    assert report.footnotes[:3] == [
        "Taufbuch Novi Sad, Pfarre, Diözesanarchiv, TB 3, S. 12",
        "Wiener Zeitung, Nr. 4",
        "Wiener Zeitung",
    ]
    hanna = section(report, "Partner und Kinder").entries[0]
    assert hanna.lines[0].refs == (4,)
    assert hanna.lines[1].refs == (5,)
    assert report.footnotes[3:5] == ["Wiener Zeitung, Heiratsanzeige", "Wiener Zeitung, Scheidung"]


def test_citation_of_missing_fact_goes_to_name(session, tmp_path):
    person = Person(given_names="Karl", surname="Berger")
    source = Source(title="Taufbuch")
    session.add_all([person, source])
    session.flush()
    session.add(Citation(source_id=source.id, person_id=person.id, fact="birth"))
    session.commit()
    (main,) = section(person_sheet(load(session, tmp_path), person.id), "Lebensdaten").entries
    assert main.lines == []
    assert main.name_refs == (1,)


def test_sources_off_gives_no_footnotes(session, tmp_path, cited):
    report = person_sheet(load(session, tmp_path, sources=False), cited["karl"].id)
    assert report.footnotes == []
    for s in report.sections:
        for entry in s.entries:
            assert entry.name_refs == ()
            assert all(line.refs == () for line in entry.lines)


def test_citations_of_living_are_left_out(session, tmp_path, cited):
    index = load(session, tmp_path, anonymize_living=True)
    report = person_sheet(index, cited["karl"].id)
    assert not any("Lena" in f or "Mia" in f for f in report.footnotes)
    lena = section(report, "Partner und Kinder").entries[3]
    assert lena.lines[0].refs == ()
    living = person_sheet(load(session, tmp_path, anonymize_living=True), cited["lebend"].id)
    assert living.footnotes == []


def test_citations_of_living_without_option(session, tmp_path, cited):
    report = person_sheet(load(session, tmp_path), cited["lebend"].id)
    assert report.footnotes == ["Wiener Zeitung, Mia"]


# --- Fotos und Anmerkungen ---------------------------------------------------------------------


def test_photo_only_if_file_exists(session, tmp_path, family_tree):
    p, _ = family_tree
    (main,) = section(person_sheet(load(session, tmp_path), p["karl"].id), "Lebensdaten").entries
    assert main.photo is None  # Datei fehlt → kein Fehler
    (tmp_path / PHOTO).write_bytes(b"x")
    (main,) = section(person_sheet(load(session, tmp_path), p["karl"].id), "Lebensdaten").entries
    assert main.photo == tmp_path / PHOTO


def test_photos_and_notes_off(session, tmp_path, family_tree):
    p, _ = family_tree
    (tmp_path / PHOTO).write_bytes(b"x")
    index = load(session, tmp_path, photos=False, notes=False)
    (main,) = section(person_sheet(index, p["karl"].id), "Lebensdaten").entries
    assert main.photo is None
    assert main.notes is None


def test_invalid_photo_name_is_ignored(session, tmp_path):
    person = Person(given_names="A", surname="B", photo_path="../geheim.jpg")
    session.add(person)
    session.commit()
    (main,) = section(person_sheet(load(session, tmp_path), person.id), "Lebensdaten").entries
    assert main.photo is None


def test_unknown_person(session, tmp_path):
    with pytest.raises(LookupError):
        person_sheet(load(session, tmp_path), 999)


def test_unknown_partner_with_children(session, tmp_path):
    mother = Person(given_names="Anna", surname="Berger")
    child = Person(given_names="Otto", surname="Berger")
    session.add_all([mother, child])
    session.flush()
    family = Family(partner1_id=mother.id, kind="unknown")
    family.children = [FamilyChild(child_id=child.id)]
    session.add(family)
    session.commit()
    entries = section(
        person_sheet(load(session, tmp_path), mother.id), "Partner und Kinder"
    ).entries
    assert [(e.person_id, e.name, e.indent) for e in entries] == [
        (None, "Partner unbekannt", 0),
        (child.id, "Otto Berger", 1),
    ]
    assert entries[0].lines == []


def test_sibling_in_two_parent_families_appears_once(session, tmp_path):
    a, b, c, me, sib = (Person(given_names=n, surname="X") for n in "ABCDE")
    session.add_all([a, b, c, me, sib])
    session.flush()
    for partner in (b, c):
        family = Family(partner1_id=a.id, partner2_id=partner.id, kind="marriage")
        family.children = [FamilyChild(child_id=me.id), FamilyChild(child_id=sib.id, position=1)]
        session.add(family)
    session.commit()
    siblings = section(person_sheet(load(session, tmp_path), me.id), "Geschwister").entries
    assert [e.person_id for e in siblings] == [sib.id]

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.gedcom_export import export_gedcom


def person(pid, given, surname, sex="U", **fields):
    return Person(id=pid, given_names=given, surname=surname, sex=sex, **fields)


def block(lines, header):
    """Zeilen eines Datensatzes (ab Kopfzeile bis zum nächsten Level-0-Eintrag)."""
    start = lines.index(header)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("0 "))
    return lines[start + 1 : end]


def test_header_and_trailer():
    lines = export_gedcom([], []).splitlines()
    assert lines[0] == "0 HEAD"
    assert "2 VERS 5.5.1" in lines
    assert "1 CHAR UTF-8" in lines
    assert "0 @U1@ SUBM" in lines
    assert lines[-1] == "0 TRLR"


def test_person_record():
    maria = person(
        1,
        "Maria",
        "Berger",
        "F",
        birth_name="Huber",
        title="Dr.",
        birth_date=FuzzyDate(qualifier="about", date1=PartialDate(year=1890)),
        birth_place="Ried",
        occupation="Bäuerin",
    )
    lines = export_gedcom([maria], []).splitlines()
    assert block(lines, "0 @I1@ INDI") == [
        "1 NAME Maria /Berger/",
        "2 GIVN Maria",
        "2 SURN Berger",
        "2 NPFX Dr.",
        "1 NAME Maria /Huber/",
        "2 TYPE birth",
        "1 SEX F",
        "1 BIRT",
        "2 DATE ABT 1890",
        "2 PLAC Ried",
        "1 OCCU Bäuerin",
    ]


def test_diverse_is_exported_as_unknown():
    lines = export_gedcom([person(1, "Alex", "Berger", "X")], []).splitlines()
    assert "1 SEX U" in lines


def test_photo_reference():
    lines = export_gedcom([person(1, "A", "B", photo_path="1-abcdef12.png")], []).splitlines()
    assert block(lines, "0 @I1@ INDI")[-3:] == [
        "1 OBJE",
        "2 FILE photos/1-abcdef12.png",
        "3 FORM png",
    ]


def test_invalid_photo_path_is_not_exported():
    lines = export_gedcom([person(1, "A", "B", photo_path="../x.jpg")], []).splitlines()
    assert "1 OBJE" not in lines


def test_multiline_note_and_at_sign():
    p = person(1, "A", "B", notes="Mail: a@b.de\nzweite Zeile")
    lines = export_gedcom([p], []).splitlines()
    assert "1 NOTE Mail: a@@b.de" in lines
    assert "2 CONT zweite Zeile" in lines


def test_family_links_and_roles():
    mother = person(1, "Maria", "Berger", "F")
    father = person(2, "Johann", "Berger", "M")
    child = person(3, "Karl", "Berger", "M")
    family = Family(
        id=1,
        partner1_id=1,  # Frau als Partner 1 → muss trotzdem WIFE werden
        partner2_id=2,
        kind="marriage",
        marriage_date=FuzzyDate(date1=PartialDate(year=1914, month=2, day=10)),
        children=[FamilyChild(child_id=3, relation="adopted")],
    )
    lines = export_gedcom([mother, father, child], [family]).splitlines()

    assert block(lines, "0 @F1@ FAM") == [
        "1 HUSB @I2@",
        "1 WIFE @I1@",
        "1 CHIL @I3@",
        "1 MARR",
        "2 DATE 10 FEB 1914",
    ]
    assert "1 FAMS @F1@" in block(lines, "0 @I1@ INDI")
    child_lines = block(lines, "0 @I3@ INDI")
    famc = child_lines.index("1 FAMC @F1@")
    assert child_lines[famc + 1] == "2 PEDI adopted"


def test_partnership_has_no_marriage_event():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="partnership", children=[])
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == []


def test_marriage_without_details():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="marriage", children=[])
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == ["1 MARR Y"]


def test_export_endpoint(client, make_person):
    make_person("Johann", "Berger")
    response = client.get("/api/export/gedcom")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert response.text.startswith("0 HEAD")
    assert "1 NAME Johann /Berger/" in response.text

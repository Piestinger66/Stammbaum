from datetime import date

from stammbaum.db.models import Family, FamilyChild, Person, Place, place_key
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.gedcom_export import build_gedcom, export_gedcom


def place(name):
    return Place(name=name, name_key=place_key(name))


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
        birth_place_ref=place("Ried"),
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


def test_diverse_is_exported_as_unknown_with_own_marker():
    # 5.5.1 kennt kein "divers": SEX U für fremde Programme, _SB_SEX X für die Rundreise.
    lines = export_gedcom([person(1, "Alex", "Berger", "X")], []).splitlines()
    sex = lines.index("1 SEX U")
    assert lines[sex + 1] == "2 _SB_SEX X"


def test_other_sexes_have_no_own_marker():
    lines = export_gedcom([person(1, "A", "B", "M"), person(2, "C", "D", "U")], []).splitlines()
    assert not any("_SB_SEX" in line for line in lines)


def test_deceased_without_date_gets_death_event():
    lines = export_gedcom([person(1, "A", "B", deceased=True)], []).splitlines()
    assert block(lines, "0 @I1@ INDI")[-1] == "1 DEAT Y"


def test_deceased_with_date_has_no_extra_marker():
    p = person(1, "A", "B", deceased=True, death_date=FuzzyDate(date1=PartialDate(year=1950)))
    lines = block(export_gedcom([p], []).splitlines(), "0 @I1@ INDI")
    assert lines[-2:] == ["1 DEAT", "2 DATE 1950"]
    assert "1 DEAT Y" not in lines


def test_long_lines_are_wrapped_with_conc():
    text = "Wort " * 120  # 600 Zeichen in einer Zeile
    lines = export_gedcom([person(1, "A", "B", notes=text.strip())], []).splitlines()
    assert all(len(line) <= 255 for line in lines)
    note = block(lines, "0 @I1@ INDI")
    first = next(i for i, line in enumerate(note) if line.startswith("1 NOTE "))
    parts = [note[first][len("1 NOTE ") :]]
    for line in note[first + 1 :]:
        assert line.startswith("2 CONC ")
        parts.append(line[len("2 CONC ") :])
    assert "".join(parts) == text.strip()
    # Nie an einem Leerzeichen trennen – manche Programme verschlucken es sonst.
    assert all(not part.endswith(" ") and not part.startswith(" ") for part in parts)


def test_long_continuation_line_is_wrapped_on_same_level():
    text = "kurz\n" + "x" * 600
    lines = export_gedcom([person(1, "A", "B", notes=text)], []).splitlines()
    note = block(lines, "0 @I1@ INDI")
    start = note.index("1 NOTE kurz")
    assert note[start + 1].startswith("2 CONT x")
    assert all(line.startswith("2 CONC x") for line in note[start + 2 :])
    assert len(note) > start + 2
    joined = note[start + 1][len("2 CONT ") :] + "".join(
        line[len("2 CONC ") :] for line in note[start + 2 :]
    )
    assert joined == "x" * 600
    assert all(len(line) <= 255 for line in lines)


PHOTO = "1-abcdef12.png"


def test_photo_reference():
    p = person(1, "A", "B", photo_path=PHOTO)
    lines = export_gedcom([p], [], photos={PHOTO}).splitlines()
    assert block(lines, "0 @I1@ INDI")[-3:] == [
        "1 OBJE",
        "2 FILE photos/1-abcdef12.png",
        "3 FORM png",
    ]


def test_without_photos_there_are_no_references():
    # Plan 16, Entscheidung 2: Ohne mitgegebene Fotos zeigte ein Verweis ins Leere.
    lines = export_gedcom([person(1, "A", "B", photo_path=PHOTO)], []).splitlines()
    assert not any("OBJE" in line or "FILE" in line for line in lines)


def test_missing_photo_file_is_skipped():
    people = [
        person(1, "A", "B", photo_path=PHOTO),
        person(2, "C", "D", photo_path="2-00000000.jpg"),
    ]
    result = build_gedcom(people, [], photos={PHOTO})
    assert result.photos == [PHOTO]
    assert "photos/2-00000000.jpg" not in result.text


def test_invalid_photo_path_is_not_exported():
    bad = "../x.jpg"
    result = build_gedcom([person(1, "A", "B", photo_path=bad)], [], photos={bad})
    assert "OBJE" not in result.text and result.photos == []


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


def test_partnership_has_own_marker_and_no_marriage_event():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="partnership", children=[])
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == [
        "1 _SB_KIND partnership"
    ]


def test_partnership_start_and_end_as_typed_events():
    family = Family(
        id=1,
        kind="partnership",
        marriage_date=FuzzyDate(qualifier="after", date1=PartialDate(year=2014)),
        marriage_place_ref=place("Ried"),
        end_date=FuzzyDate(date1=PartialDate(year=2020)),
        children=[],
    )
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == [
        "1 _SB_KIND partnership",
        "1 EVEN",
        "2 TYPE Partnerschaft",
        "2 DATE AFT 2014",
        "2 PLAC Ried",
        "2 _SB_FIELD start",
        "1 EVEN",
        "2 TYPE Trennung",
        "2 DATE 2020",
        "2 _SB_FIELD end",
    ]


def test_unknown_kind_with_start_date():
    family = Family(
        id=1, kind="unknown", marriage_date=FuzzyDate(date1=PartialDate(year=1900)), children=[]
    )
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == [
        "1 EVEN",
        "2 TYPE Verbindung",
        "2 DATE 1900",
        "2 _SB_FIELD start",
    ]


def test_unknown_kind_has_no_marker():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="unknown", children=[])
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
    # Sicherer Standard: ohne Parameter werden Lebende anonymisiert.
    assert "1 NAME Lebend /Berger/" in response.text
    assert "Johann" not in response.text


def test_export_endpoint_complete_on_request(client, make_person):
    make_person("Johann", "Berger")
    response = client.get("/api/export/gedcom", params={"anonymize_living": "false"})
    assert "1 NAME Johann /Berger/" in response.text


def test_export_summary_counts_living(client, make_person):
    make_person("Lena", "Berger")  # keine Daten → lebend
    make_person("Karl", "Berger", deceased=True)
    make_person("Anna", "Berger", birth_date={"date1": {"year": 1850}})
    response = client.get("/api/export/gedcom/summary")
    assert response.status_code == 200
    assert response.json() == {"living": 1, "total": 3}


# --- Datenschutz-Filter (Plan 9) ---

TODAY = date(2026, 11, 13)
OLD = FuzzyDate(date1=PartialDate(year=1850))
YOUNG = FuzzyDate(date1=PartialDate(year=1990, month=5, day=4))


def anonymized(persons, families=()):
    # Foto vorhanden – trotzdem darf es bei Lebenden nicht erscheinen (Plan 16, Entscheidung 3)
    return export_gedcom(
        persons, list(families), anonymize_living=True, today=TODAY, photos={PHOTO}
    ).splitlines()


def test_living_person_is_anonymized_but_keeps_links():
    living = person(
        1,
        "Lena",
        "Berger",
        "F",
        birth_name="Huber",
        title="Dr.",
        birth_date=YOUNG,
        birth_place_ref=place("Ried"),
        occupation="Ärztin",
        notes="Telefon 0123\nzweite Zeile",
        photo_path="1-abcdef12.png",
    )
    parents = Family(
        id=1,
        partner1_id=None,
        partner2_id=None,
        kind="unknown",
        children=[FamilyChild(child_id=1, relation="adopted")],
    )
    own = Family(id=2, partner1_id=1, partner2_id=None, kind="unknown", children=[])
    lines = anonymized([living], [parents, own])

    assert block(lines, "0 @I1@ INDI") == [
        "1 NAME Lebend /Berger/",
        "2 SURN Berger",
        "1 SEX F",
        "1 FAMS @F2@",
        "1 FAMC @F1@",
        "2 PEDI adopted",
    ]
    text = "\n".join(lines)
    for secret in ("Lena", "Huber", "Dr.", "1990", "Ried", "Ärztin", "Telefon", "zweite", "1-abc"):
        assert secret not in text


def test_living_person_without_surname():
    lines = anonymized([person(1, "Lena", "", birth_date=YOUNG)])
    assert block(lines, "0 @I1@ INDI") == ["1 NAME Lebend //", "1 SEX U"]


def test_deceased_persons_stay_complete():
    flagged = person(1, "Karl", "Berger", "M", deceased=True, occupation="Schmied")
    old = person(2, "Anna", "Berger", "F", birth_date=OLD)
    lines = anonymized([flagged, old])
    assert "1 NAME Karl /Berger/" in lines
    assert "1 OCCU Schmied" in lines
    assert "1 NAME Anna /Berger/" in lines
    assert "2 DATE 1850" in lines


def test_family_with_living_partner_hides_details():
    family = Family(
        id=1,
        partner1_id=1,
        partner2_id=2,
        kind="marriage",
        marriage_date=FuzzyDate(date1=PartialDate(year=2015)),
        marriage_place_ref=place("Linz"),
        end_date=FuzzyDate(date1=PartialDate(year=2020)),
        children=[],
    )
    persons = [person(1, "A", "B", "M", birth_date=OLD), person(2, "C", "B", "F", birth_date=YOUNG)]
    assert block(anonymized(persons, [family]), "0 @F1@ FAM") == [
        "1 HUSB @I1@",
        "1 WIFE @I2@",
        "1 MARR Y",
    ]


def test_family_of_deceased_keeps_details():
    family = Family(
        id=1,
        partner1_id=1,
        partner2_id=None,
        kind="marriage",
        marriage_date=FuzzyDate(date1=PartialDate(year=1875)),
        children=[],
    )
    lines = anonymized([person(1, "A", "B", "M", birth_date=OLD)], [family])
    assert block(lines, "0 @F1@ FAM") == ["1 HUSB @I1@", "1 MARR", "2 DATE 1875"]


def test_without_filter_living_persons_are_complete():
    lines = export_gedcom([person(1, "Lena", "Berger", birth_date=YOUNG)], []).splitlines()
    assert "1 NAME Lena /Berger/" in lines


# --- GEDCOM 7.0 (Plan 16) ---------------------------------------------------------------------


def export7(persons, families=(), **options):
    return export_gedcom(persons, list(families), version="7.0", **options).splitlines()


def test_header_7():
    lines = export7([])
    assert lines[:5] == ["0 HEAD", "1 GEDC", "2 VERS 7.0", "1 SOUR AHNENGRUEN", "2 NAME Ahnengrün"]
    text = "\n".join(lines)
    assert "CHAR" not in text and "FORM LINEAGE" not in text and "SUBM" not in text
    assert lines[-1] == "0 TRLR"


def test_person_record_7():
    maria = person(1, "Maria", "Berger", "F", birth_name="Huber", title="Dr.")
    assert block(export7([maria]), "0 @I1@ INDI") == [
        "1 NAME Maria /Berger/",
        "2 GIVN Maria",
        "2 SURN Berger",
        "2 NPFX Dr.",
        "1 NAME Maria /Huber/",
        "2 TYPE BIRTH",
        "1 SEX F",
    ]


def test_diverse_is_official_in_7():
    lines = block(export7([person(1, "Alex", "Berger", "X")]), "0 @I1@ INDI")
    assert "1 SEX X" in lines
    assert not any("_SB_SEX" in line for line in lines)


def test_pedigree_is_upper_case_in_7():
    family = Family(
        id=1, partner1_id=None, partner2_id=None, kind="unknown",
        children=[FamilyChild(child_id=1, relation="foster")],
    )  # fmt: skip
    lines = block(export7([person(1, "A", "B")], [family]), "0 @I1@ INDI")
    assert lines[lines.index("1 FAMC @F1@") + 1] == "2 PEDI FOSTER"


def test_long_lines_are_not_wrapped_in_7():
    lines = export7([person(1, "A", "B", notes="x" * 600)])
    assert "1 NOTE " + "x" * 600 in lines
    assert not any(" CONC " in line for line in lines)


def test_at_sign_is_doubled_only_at_the_start_in_7():
    p = person(1, "A", "B", notes="Mail: a@b.de\n@Anfang")
    lines = export7([p])
    assert "1 NOTE Mail: a@b.de" in lines
    assert "2 CONT @@Anfang" in lines


def test_photo_is_a_media_record_with_crop_in_7():
    p = person(
        1, "A", "B", photo_path=PHOTO, photo_crop_left=10, photo_crop_top=20, photo_crop_size=30
    )
    result = build_gedcom([p], [], version="7.0", photos={PHOTO})
    lines = result.text.splitlines()
    assert block(lines, "0 @I1@ INDI")[-6:] == [
        "1 OBJE @O1@",
        "2 CROP",
        "3 TOP 20",
        "3 LEFT 10",
        "3 HEIGHT 30",
        "3 WIDTH 30",
    ]
    assert block(lines, "0 @O1@ OBJE") == ["1 FILE photos/1-abcdef12.png", "2 FORM image/png"]
    assert result.photos == [PHOTO]
    assert "_SB_CROP" not in result.text


def test_photo_without_crop_in_7():
    lines = export7([person(1, "A", "B", photo_path=PHOTO)], photos={PHOTO})
    assert block(lines, "0 @I1@ INDI")[-1] == "1 OBJE @O1@"


def test_living_person_has_no_photo_in_7():
    young = person(1, "Lena", "Berger", "F", birth_date=YOUNG, photo_path=PHOTO)
    result = build_gedcom(
        [young], [], version="7.0", photos={PHOTO}, anonymize_living=True, today=TODAY
    )
    assert "OBJE" not in result.text and result.photos == []


def test_partnership_keeps_own_markers_in_7():
    family = Family(
        id=1, partner1_id=None, partner2_id=None, kind="partnership", children=[],
        marriage_date=FuzzyDate(date1=PartialDate(year=1990)),
    )  # fmt: skip
    assert block(export7([], [family]), "0 @F1@ FAM") == [
        "1 _SB_KIND partnership",
        "1 EVEN",
        "2 TYPE Partnerschaft",
        "2 DATE 1990",
        "2 _SB_FIELD start",
    ]


def test_unknown_version_is_refused():
    import pytest

    with pytest.raises(ValueError):
        export_gedcom([], [], version="6.0")

"""GEDCOM lesen, Schicht 1 (Plan 12, Schritt 2): Datei → Datensätze. Weiß nichts von Personen."""

import time

import pytest

from stammbaum.services.gedcom_read import decode, decode_ansel, read_gedcom


def ged(*lines: str, char: str = "UTF-8") -> str:
    return "\n".join(["0 HEAD", f"1 CHAR {char}", *lines, "0 TRLR"]) + "\n"


# --- Zeilen und Ebenen -----------------------------------------------------------------------


def test_records_with_xref_and_children():
    data = ged("0 @I1@ INDI", "1 NAME Karl /Berger/", "2 GIVN Karl", "1 SEX M").encode()
    file = read_gedcom(data)
    (indi,) = file.records_of("INDI")
    assert indi.xref == "@I1@" and indi.level == 0
    name = indi.first("NAME")
    assert name.value == "Karl /Berger/"
    assert name.value_of("GIVN") == "Karl"
    assert indi.value_of("SEX") == "M"
    assert file.by_xref["@I1@"] is indi
    assert file.problems == []


def test_head_and_trailer_are_records_too():
    file = read_gedcom(ged().encode())
    assert [r.tag for r in file.records] == ["HEAD", "TRLR"]


def test_all_returns_every_child_with_tag():
    file = read_gedcom(ged("0 @I1@ INDI", "1 OCCU Bauer", "1 OCCU Wirt").encode())
    assert [n.value for n in file.records_of("INDI")[0].all("OCCU")] == ["Bauer", "Wirt"]


def test_missing_values_are_empty_and_unknown_tags_none():
    file = read_gedcom(ged("0 @F1@ FAM", "1 MARR").encode())
    fam = file.records_of("FAM")[0]
    assert fam.first("MARR").value == ""
    assert fam.first("DIV") is None
    assert fam.value_of("DIV") is None


def test_pointer_values_stay_as_they_are():
    file = read_gedcom(ged("0 @F1@ FAM", "1 HUSB @I1@", "1 CHIL @I2@").encode())
    fam = file.records_of("FAM")[0]
    assert fam.value_of("HUSB") == "@I1@"
    assert [c.value for c in fam.all("CHIL")] == ["@I2@"]


def test_double_at_is_unescaped_in_text():
    file = read_gedcom(ged("0 @I1@ INDI", "1 NOTE Mail: a@@b.de").encode())
    assert file.records_of("INDI")[0].value_of("NOTE") == "Mail: a@b.de"


def ged7(*lines: str) -> bytes:
    return ("\n".join(["0 HEAD", "1 GEDC", "2 VERS 7.0", *lines, "0 TRLR"]) + "\n").encode()


def test_version_from_header():
    assert read_gedcom(ged7()).version == "7.0"
    assert read_gedcom(ged("1 GEDC", "2 VERS 5.5.1").encode()).version == "5.5.1"
    assert read_gedcom(ged().encode()).version is None


def test_gedcom7_unescapes_only_a_leading_double_at():
    # 7.0: nur ein @@ am Anfang eines Werts steht für @, alles andere bleibt (escapes.ged)
    file = read_gedcom(
        ged7(
            "0 @I1@ INDI",
            "1 NOTE me@example.com",
            "2 CONT @@me and @I are handles.",
            "2 CONT @@@@@ has four.",
            "0 @N1@ SNOTE doubled @@ internal stays",
        )
    )
    assert file.records_of("INDI")[0].value_of("NOTE") == (
        "me@example.com\n@me and @I are handles.\n@@@@ has four."
    )
    assert file.records_of("SNOTE")[0].value == "doubled @@ internal stays"


def test_conc_and_cont_are_merged():
    file = read_gedcom(
        ged(
            "0 @I1@ INDI",
            "1 NOTE Erste Zei",
            "2 CONC le",
            "2 CONT zweite Zeile",
            "2 CONT",
            "2 CONT vierte",
        ).encode()
    )
    note = file.records_of("INDI")[0].first("NOTE")
    assert note.value == "Erste Zeile\nzweite Zeile\n\nvierte"
    assert note.children == []


def test_note_record_with_text_on_level_zero():
    file = read_gedcom(ged("0 @N1@ NOTE Erster Teil", "1 CONT zweiter Teil").encode())
    assert file.by_xref["@N1@"].value == "Erster Teil\nzweiter Teil"


# --- Robustheit ------------------------------------------------------------------------------


def test_tolerates_blank_lines_indent_line_endings_and_lowercase():
    text = "0 HEAD\r\n\r\n  0 @I1@ indi\r1 name Anna /Huber/\n\n0 TRLR\r\n"
    file = read_gedcom(text.encode())
    (indi,) = file.records_of("INDI")
    assert indi.value_of("NAME") == "Anna /Huber/"


def test_long_lines_are_fine():
    file = read_gedcom(ged("0 @I1@ INDI", "1 NOTE " + "x" * 1000).encode())
    assert len(file.records_of("INDI")[0].value_of("NOTE")) == 1000


def test_lines_without_structure_are_appended_to_the_previous_value():
    # MyHeritage bricht HTML-Notizen ohne CONT um – der Text gehört zur Notiz davor.
    file = read_gedcom(
        ged(
            "0 @I1@ INDI",
            "1 NOTE <p>Erster Teil",
            "2 CONT <div>zweiter Teil</div>",
            "<p>ohne Ebene</p>",
            "<p>noch eine</p>",
            "1 SEX F",
        ).encode()
    )
    indi = file.records_of("INDI")[0]
    assert indi.value_of("NOTE") == (
        "<p>Erster Teil\n<div>zweiter Teil</div>\n<p>ohne Ebene</p>\n<p>noch eine</p>"
    )
    assert indi.value_of("SEX") == "F"
    assert file.problems == [
        "2 Zeilen ohne GEDCOM-Aufbau wurden an die Angabe davor angehängt (erste: Zeile 6)."
    ]


def test_char_is_found_with_mac_line_endings():
    # Nur CR als Zeilenende (alte Mac-Programme, Torture-Test TGC55C.ged)
    data = "\r".join(["0 HEAD", "1 CHAR ANSEL", "0 @I1@ INDI", "1 NAME J\xe8urgen", "0 TRLR"])
    file = read_gedcom(data.encode("latin-1"))
    assert file.encoding == "ANSEL"
    assert file.records_of("INDI")[0].value_of("NAME") == "Jürgen"


def test_level_jump_is_attached_to_last_node_and_reported():
    file = read_gedcom(ged("0 @I1@ INDI", "1 BIRT", "3 DATE 1890").encode())
    assert file.records_of("INDI")[0].first("BIRT").value_of("DATE") == "1890"
    assert any("Ebene" in p for p in file.problems)


def test_content_after_trailer_is_ignored():
    file = read_gedcom((ged() + "0 @I9@ INDI\n").encode())
    assert file.records_of("INDI") == []


def test_empty_or_non_gedcom_file_is_rejected():
    with pytest.raises(ValueError, match="GEDCOM"):
        read_gedcom(b"")
    with pytest.raises(ValueError, match="GEDCOM"):
        read_gedcom(b"PK\x03\x04 das ist ein ZIP")


# --- Zeichensätze ----------------------------------------------------------------------------


def test_utf8_with_and_without_bom():
    text = ged("0 @I1@ INDI", "1 NAME Jürgen /Müller/")
    for data in (text.encode("utf-8"), b"\xef\xbb\xbf" + text.encode("utf-8")):
        file = read_gedcom(data)
        assert file.records_of("INDI")[0].value_of("NAME") == "Jürgen /Müller/"
        assert file.encoding == "UTF-8"


@pytest.mark.parametrize("codec", ["utf-16-le", "utf-16-be"])
def test_utf16_with_and_without_bom(codec):
    text = ged("0 @I1@ INDI", "1 NAME Zoë /Æbelø/", char="UNICODE")
    bom = "﻿".encode(codec)
    for data in (text.encode(codec), bom + text.encode(codec)):
        file = read_gedcom(data)
        assert file.records_of("INDI")[0].value_of("NAME") == "Zoë /Æbelø/"
        assert file.encoding == "UTF-16"


@pytest.mark.parametrize("char", ["ANSI", "WINDOWS", "IBM WINDOWS", "CP1252"])
def test_windows_1252(char):
    data = ged("0 @I1@ INDI", "1 NAME Jürgen /Weiß/", char=char).encode("cp1252")
    file = read_gedcom(data)
    assert file.records_of("INDI")[0].value_of("NAME") == "Jürgen /Weiß/"
    assert file.encoding == "Windows-1252"


def test_declared_utf8_that_is_not_falls_back_to_1252_with_note():
    data = ged("0 @I1@ INDI", "1 NAME Jürgen /Weiß/").encode("cp1252")
    file = read_gedcom(data)
    assert file.records_of("INDI")[0].value_of("NAME") == "Jürgen /Weiß/"
    assert file.encoding == "Windows-1252"
    assert any("Zeichensatz" in p for p in file.problems)


def test_missing_char_guesses_utf8_then_1252():
    no_char = "0 HEAD\n0 @I1@ INDI\n1 NAME Jörg /Öz/\n0 TRLR\n"
    assert decode(no_char.encode("utf-8"))[1] == "UTF-8"
    assert decode(no_char.encode("cp1252"))[1] == "Windows-1252"


def test_ansel_diacritics_come_before_the_letter():
    # ü = E8 (Trema) + u, é = E2 (Akut) + e, ß = CF (GEDCOM-Erweiterung), Ø = A2, ł = B1
    raw = b"M\xe8uller Ren\xe2e Wei\xcf \xa2stergaard \xb1\xe2od\xe2z"
    assert decode_ansel(raw) == "Müller René Weiß Østergaard łódź"


def test_ansel_file():
    data = ged("0 @I1@ INDI", "1 NAME J\xe8urgen /M\xe8uller/", char="ANSEL").encode("latin-1")
    file = read_gedcom(data)
    assert file.records_of("INDI")[0].value_of("NAME") == "Jürgen /Müller/"
    assert file.encoding == "ANSEL"


def test_ansel_unknown_byte_becomes_replacement_char():
    assert decode_ansel(b"a\x90b") == "a�b"


def test_reads_own_export_including_wrapped_lines():
    from stammbaum.db.models import Person
    from stammbaum.services.gedcom_export import export_gedcom

    # Der Export kürzt Leerzeichen am Zeilenende – deshalb ohne.
    note = ("Wort " * 120).strip() + "\nzweite Zeile mit @-Zeichen"
    text = export_gedcom([Person(id=1, given_names="Ä", surname="Ö", sex="X", notes=note)], [])
    file = read_gedcom(text.encode("utf-8"))
    indi = file.by_xref["@I1@"]
    assert indi.value_of("NOTE") == note
    assert indi.first("SEX").value_of("_SB_SEX") == "X"
    assert file.problems == []


@pytest.mark.parametrize("line", ["2 CONC " + "a" * 100, "x" * 100], ids=["CONC", "lose Zeilen"])
def test_many_continuation_lines_are_read_in_linear_time(line):
    # Jede Fortsetzung kopierte früher den ganzen bisherigen Wert (quadratisch): diese 4 MB
    # brauchten rund 18 s, eine präparierte 100-MB-Datei hätte den Import tagelang blockiert.
    lines = 40_000
    text = "0 HEAD\n0 @I1@ INDI\n1 NOTE x\n" + (line + "\n") * lines + "0 TRLR\n"
    start = time.perf_counter()
    note = read_gedcom(text.encode("utf-8")).by_xref["@I1@"].value_of("NOTE")
    assert time.perf_counter() - start < 3
    piece = line.removeprefix("2 CONC ")
    expected = "x" + ("" if line.startswith("2 CONC") else "\n").join([""] + [piece] * lines)
    assert note == expected

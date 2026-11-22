"""GEDCOM lesen, Schicht 2 (Plan 12, Schritt 4): Datensätze → Personen, Familien, Bericht."""

import time

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Citation, Family, Person
from stammbaum.db.session import make_engine
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier
from stammbaum.services import testfamily
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_dates import format_german_date
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_read import read_gedcom


def ged(*lines: str) -> bytes:
    return ("\n".join(["0 HEAD", "1 CHAR UTF-8", *lines, "0 TRLR"]) + "\n").encode()


def run(session: Session, *lines: str):
    report = import_gedcom(session, read_gedcom(ged(*lines)))
    session.commit()
    persons = list(session.scalars(select(Person).order_by(Person.id)))
    families = list(session.scalars(select(Family).order_by(Family.id)))
    return report, persons, families


# --- Datum auf Deutsch (für Anmerkungen) -----------------------------------------------------


def test_format_german_date():
    def d(year, month=None, day=None):
        return PartialDate(year=year, month=month, day=day)

    assert format_german_date(FuzzyDate(date1=d(1890, 3, 12))) == "12.03.1890"
    assert format_german_date(FuzzyDate(date1=d(1890, 3))) == "03.1890"
    assert format_german_date(FuzzyDate(qualifier=Qualifier.ABOUT, date1=d(1890))) == "um 1890"
    assert format_german_date(FuzzyDate(qualifier=Qualifier.BEFORE, date1=d(1890))) == "vor 1890"
    assert format_german_date(FuzzyDate(qualifier=Qualifier.AFTER, date1=d(1890))) == "nach 1890"
    between = FuzzyDate(qualifier=Qualifier.BETWEEN, date1=d(1918), date2=d(1921))
    assert format_german_date(between) == "zwischen 1918 und 1921"


# --- Namen -----------------------------------------------------------------------------------


def test_name_from_text(session):
    _, (p,), _ = run(session, "0 @I1@ INDI", "1 NAME Karl  Josef /Berger/")
    assert (p.given_names, p.surname) == ("Karl Josef", "Berger")


def test_givn_and_surn_win_over_text(session):
    _, (p,), _ = run(
        session, "0 @I1@ INDI", "1 NAME K. /B./", "2 GIVN Karl", "2 SURN Berger", "2 NPFX Dr."
    )
    assert (p.given_names, p.surname, p.title) == ("Karl", "Berger", "Dr.")


def test_the_more_complete_name_part_wins(session):
    # Torture-Test: GIVN nennt nur den ersten Vornamen, der Text beide; SPFX gehört zum Nachnamen.
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Joseph Tag /Torture/",
        "2 GIVN Joseph",
        "2 SPFX Le",
        "2 SURN Torture",
    )
    assert (p.given_names, p.surname) == ("Joseph Tag", "Le Torture")


def test_title_and_nickname_in_name_text_do_not_count_as_given_names(session):
    # maximal70.ged: NAME Lt. Cmndr. Joseph "John" /de Allen/ jr. mit NPFX, GIVN, NICK
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        '1 NAME Lt. Cmndr. Joseph "John" /de Allen/ jr.',
        "2 NPFX Lt. Cmndr.",
        "2 GIVN Joseph",
        "2 NICK John",
        "2 SPFX de",
        "2 SURN Allen",
    )
    assert (p.title, p.given_names, p.surname) == ("Lt. Cmndr.", "Joseph", "de Allen")


def test_alias_without_name_and_adoption_details(session):
    _, (p, _), _ = run(
        session,
        "0 @I1@ INDI",
        "1 ALIA @I2@",
        "1 ADOP",
        "2 DATE 1950",
        "2 FAMC @VOID@",
        "3 ADOP HUSB",
        "0 @I2@ INDI",
    )
    assert p.notes == "Adoption: 1950, adoptiert vom Ehemann"


def test_notes_and_sources_of_names_are_kept(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "2 NOTE Schreibweise laut Taufbuch",
        "2 SOUR Taufbuch Ried",
        "3 PAGE S. 4",
    )
    # Plan 18: die Quelle wird ein Beleg zum Namen, nicht mehr eine Zeile in den Anmerkungen
    assert p.notes.splitlines() == ["Anmerkung zum Namen: Schreibweise laut Taufbuch"]
    (citation,) = session.scalars(select(Citation)).all()
    assert (citation.fact, citation.source.title, citation.page) == (
        "name",
        "Taufbuch Ried",
        "S. 4",
    )


def test_name_without_slashes_is_given_name(session):
    _, (p,), _ = run(session, "0 @I1@ INDI", "1 NAME Karl")
    assert (p.given_names, p.surname) == ("Karl", "")


def test_long_name_with_continuation_line_does_not_hang(session):
    # ReDoS: Zerlegen dieses Namens dauerte früher quadratisch lange (hier Minuten).
    start = time.perf_counter()
    _, persons, _ = run(session, "0 @I1@ INDI", "1 NAME a/" + "x" * 200_000 + "/y", "2 CONT z")
    assert len(persons) == 1
    assert time.perf_counter() - start < 5


def test_birth_name_from_second_name_with_type(session):
    _, (p,), _ = run(
        session, "0 @I1@ INDI", "1 NAME Maria /Berger/", "1 NAME Maria /Huber/", "2 TYPE maiden"
    )
    assert (p.surname, p.birth_name) == ("Berger", "Huber")


def test_birth_name_first_even_when_listed_first(session):
    _, (p,), _ = run(
        session, "0 @I1@ INDI", "1 NAME Maria /Huber/", "2 TYPE birth", "1 NAME Maria /Berger/"
    )
    assert (p.surname, p.birth_name) == ("Berger", "Huber")


def test_married_name_makes_first_name_the_birth_name(session):
    _, (a, b), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Maria /Huber/",
        "2 _MARNM Berger",
        "0 @I2@ INDI",
        "1 NAME Anna /Wolf/",
        "1 NAME Anna /Lindner/",
        "2 TYPE married",
    )
    assert (a.surname, a.birth_name) == ("Berger", "Huber")
    assert (b.surname, b.birth_name) == ("Lindner", "Wolf")


def test_further_names_and_suffix_go_to_notes(session):
    report, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/ der Ältere",
        "1 NAME Charles /Burger/",
        "2 TYPE aka",
        "2 NICK Kalle",
    )
    assert p.notes.splitlines() == [
        "Namenszusatz: der Ältere",
        "Weiterer Name: Charles Burger",
        "Rufname: Kalle",
    ]
    assert report.in_notes["Weiterer Name"] == 1


# --- Geschlecht, Geburt, Tod -----------------------------------------------------------------


def test_sex(session):
    _, persons, _ = run(
        session,
        *("0 @I1@ INDI", "1 SEX M", "0 @I2@ INDI", "1 SEX f", "0 @I3@ INDI", "1 SEX U"),
        *("0 @I4@ INDI", "1 SEX U", "2 _SB_SEX X", "0 @I5@ INDI", "1 SEX X", "0 @I6@ INDI"),
    )
    assert [p.sex for p in persons] == ["M", "F", "U", "X", "X", "U"]


def test_birth_and_death(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 BIRT",
        "2 DATE ABT 1890",
        "2 PLAC Ried",
        "1 DEAT",
        "2 DATE 3 NOV 1956",
        "2 PLAC Augsburg",
    )
    assert p.birth_date == FuzzyDate(qualifier="about", date1=PartialDate(year=1890))
    assert p.birth_place == "Ried"
    assert p.death_date == FuzzyDate(date1=PartialDate(year=1956, month=11, day=3))
    assert (p.death_place, p.deceased) == ("Augsburg", True)
    assert p.notes is None


def test_death_or_burial_without_details_means_deceased(session):
    _, persons, _ = run(
        session, "0 @I1@ INDI", "1 DEAT Y", "0 @I2@ INDI", "1 BURI", "0 @I3@ INDI", "1 SEX M"
    )
    assert [p.deceased for p in persons] == [True, True, False]
    assert persons[0].death_date is None and persons[0].notes is None
    assert persons[1].notes == "Beerdigung"


def test_unreadable_date_goes_to_notes_and_report(session):
    report, (p,), _ = run(
        session, "0 @I1@ INDI", "1 NAME Karl /Berger/", "1 BIRT", "2 DATE (im Krieg)", "2 PLAC Ried"
    )
    assert p.birth_date is None and p.birth_place == "Ried"
    assert p.notes == "Geburt: (im Krieg)"
    assert report.dates == ["Karl Berger: Geburt „(im Krieg)“"]


def test_date_phrase_and_time_of_gedcom7(session):
    # 7.0: PHRASE = Wortlaut der Quelle zum Datum, TIME = Uhrzeit (maximal70.ged)
    report, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "1 BIRT",
        "2 DATE 12 MAR 1890",
        "3 TIME 16:02",
        "3 PHRASE am Nachmittag",
        "1 DEAT",
        "2 DATE",
        "3 PHRASE kurz nach dem Krieg",
        "1 CHR",
        "2 DATE JULIAN 3 MAY 1690",
        "3 PHRASE Pfingstsonntag",
    )
    assert p.birth_date == FuzzyDate(date1=PartialDate(year=1890, month=3, day=12))
    assert p.death_date is None and p.deceased
    assert p.notes.splitlines() == [
        "Geburt: Uhrzeit 16:02, „am Nachmittag“",
        "Tod: „kurz nach dem Krieg“",
        "Taufe: JULIAN 3 MAY 1690 („Pfingstsonntag“)",
    ]
    assert report.dates == []


def test_details_of_birth_go_to_notes(session):
    _, (p,), _ = run(
        session, "0 @I1@ INDI", "1 DEAT", "2 DATE 1950", "2 CAUS Lungenentzündung", "2 AGE 60y"
    )
    assert p.death_date is not None
    assert p.notes == "Tod: Ursache: Lungenentzündung, Alter: 60y"


def test_occupations_are_joined(session):
    _, (p,), _ = run(session, "0 @I1@ INDI", "1 OCCU Bauer", "1 OCCU Wirt")
    assert p.occupation == "Bauer, Wirt"


# --- Anmerkungen -----------------------------------------------------------------------------


def test_notes_inline_and_as_record(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NOTE Erste Zeile",
        "2 CONT zweite Zeile",
        "1 NOTE @N1@",
        "0 @N1@ NOTE Aus dem Datensatz",
    )
    assert p.notes == "Erste Zeile\nzweite Zeile\nAus dem Datensatz"


def test_events_go_to_notes_in_order(session):
    report, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NOTE Text",
        "1 CHR",
        "2 DATE 12 MAR 1890",
        "2 PLAC Augsburg",
        "1 RESI Hauptstraße 3",
        "2 DATE 1900",
        "2 PLAC Ried",
        "1 RELI katholisch",
        "1 EVEN",
        "2 TYPE Militärdienst",
        "2 DATE BET 1914 AND 1918",
    )
    assert p.notes == (
        "Text\n\n"
        "Taufe: 12.03.1890 in Augsburg\n"
        "Wohnort: Hauptstraße 3, 1900 in Ried\n"
        "Religion: katholisch\n"
        "Militärdienst: zwischen 1914 und 1918"
    )
    assert report.in_notes["Taufe"] == 1 and report.in_notes["Militärdienst"] == 1


def test_sources_inline_and_as_record(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 SOUR @S1@",
        "2 PAGE S. 12",
        "1 SOUR Mündlich von Oma",
        "1 BAPM",
        "2 SOUR @S1@",
        "0 @S1@ SOUR",
        "1 TITL Kirchenbuch Ried",
    )
    # Plan 18: Quellen am Datensatz werden Belege „allgemein“; bei anderen Ereignissen (Taufe)
    # bleibt die Zeile in den Anmerkungen.
    assert p.notes.splitlines() == ["Taufe: Quelle: Kirchenbuch Ried"]
    rows = [(c.fact, c.source.title, c.page) for c in session.scalars(select(Citation))]
    assert rows == [
        ("general", "Kirchenbuch Ried", "S. 12"),
        ("general", "Mündlich von Oma", None),
    ]


def test_unknown_custom_tags_with_value_go_to_notes_technical_ones_not(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 _UID 1234ABCD",
        "1 RIN 7",
        "1 CHAN",
        "2 DATE 1 JAN 2000",
        "1 _GODP Pate Hans",
    )
    assert p.notes == "_GODP: Pate Hans"


def test_html_notes_become_plain_text(session):
    # MyHeritage schreibt Notizen als HTML.
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NOTE <p>Erster&nbsp;Absatz mit <b>fett</b><br />neue Zeile</p>",
        "2 CONT <div id='x'>&nbsp;</div>",
        "2 CONT <p>Zweiter &amp; letzter</p>",
    )
    assert p.notes == "Erster Absatz mit fett\nneue Zeile\n\nZweiter & letzter"


def test_plain_notes_with_angle_brackets_stay_untouched(session):
    _, (p,), _ = run(session, "0 @I1@ INDI", "1 NOTE Alter <5 Jahre & >2 Monate")
    assert p.notes == "Alter <5 Jahre & >2 Monate"


def test_notes_full_of_unclosed_tags_do_not_stall_the_import(session):
    # Präparierte Notiz „<b<b<b…“ ohne „>“: Die Tag-Suche lief von jedem „<“ bis ans Textende
    # (quadratisch – bei 10 MB stundenlang). Hier dauerte das früher rund eine Minute.
    unclosed = "<b" * 200_000
    start = time.perf_counter()
    _, (p, q), _ = run(
        session,
        "0 @I1@ INDI",
        f"1 NOTE {unclosed}",
        "0 @I2@ INDI",
        f"1 NOTE <p>fett</p>{unclosed}",
    )
    assert time.perf_counter() - start < 5
    assert p.notes == unclosed
    assert q.notes == f"fett\n\n{unclosed}"


def test_notes_on_family_links_alias_and_associates(session):
    _, (karl, *_), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "1 FAMC @F1@",
        "2 NOTE Pflegeeltern laut Gemeindeakte",
        "1 FAMS @F2@",
        "2 NOTE Zweite Ehe",
        "1 ALIA @I2@",
        "1 ASSO @I3@",
        "2 RELA Taufpate",
        "1 RESN locked",
        "1 SLGC",
        "2 DATE 1900",
        "0 @I2@ INDI",
        "1 NAME Carl /Börger/",
        "0 @I3@ INDI",
        "1 NAME Hans /Huber/",
        "0 @F1@ FAM",
        "1 CHIL @I1@",
        "0 @F2@ FAM",
        "1 HUSB @I1@",
    )
    assert karl.notes.splitlines() == [
        "Anmerkung zu den Eltern: Pflegeeltern laut Gemeindeakte",
        "Anmerkung zur Partnerschaft: Zweite Ehe",
        "Alias: Carl Börger",
        "Bezugsperson: Hans Huber (Taufpate)",
        "Sperrvermerk: locked",
        "HLT-Siegelung an Eltern: 1900",
    ]


# Fotos (Plan 14): siehe test_gedcom_import_photos.py


# --- Familien --------------------------------------------------------------------------------


FAMILY = (
    *("0 @I1@ INDI", "1 NAME Karl /Berger/", "1 SEX M", "1 FAMS @F1@"),
    *("0 @I2@ INDI", "1 NAME Hedwig /Berger/", "1 SEX F", "1 FAMS @F1@"),
    *("0 @I3@ INDI", "1 NAME Lena /Berger/", "1 FAMC @F1@"),
    *("0 @I4@ INDI", "1 NAME Paul /Berger/", "1 FAMC @F1@", "2 PEDI adopted"),
)


def test_family_with_marriage_and_children_in_order(session):
    _, persons, (fam,) = run(
        session,
        *FAMILY,
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 WIFE @I2@",
        "1 CHIL @I4@",
        "1 CHIL @I3@",
        "1 MARR",
        "2 DATE 1945",
        "2 PLAC Ried",
        "1 DIV",
        "2 DATE 1960",
    )
    karl, hedwig, lena, paul = persons
    assert (fam.partner1_id, fam.partner2_id) == (karl.id, hedwig.id)
    assert fam.kind == "marriage"
    assert fam.marriage_date == FuzzyDate(date1=PartialDate(year=1945))
    assert fam.marriage_place == "Ried"
    assert fam.end_date == FuzzyDate(date1=PartialDate(year=1960))
    assert [(c.child_id, c.relation) for c in fam.children] == [
        (paul.id, "adopted"),
        (lena.id, "birth"),
    ]


def test_remarriage_in_one_family_becomes_two_families(session):
    # remarriage1.ged (7.0): Heirat → Scheidung → erneute Heirat in EINER Familie.
    # Bei uns wie remarriage2.ged: zwei Familien desselben Paares; Kinder bei der ersten.
    report, (john, jane, kid), families = run(
        session,
        *("0 @I1@ INDI", "1 NAME John /Public/", "1 SEX M"),
        *("0 @I2@ INDI", "1 NAME Jane /Doe/", "1 SEX F"),
        *("0 @I3@ INDI", "1 NAME Kid /Public/"),
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 WIFE @I2@",
        "1 CHIL @I3@",
        "1 MARR",
        "2 DATE 1 APR 1911",
        "1 DIV",
        "2 DATE 2 MAY 1912",
        "1 MARR",
        "2 DATE 4 JUL 1914",
        "2 PLAC Ried",
    )
    first, second = families
    assert (first.marriage_date, first.end_date) == (
        FuzzyDate(date1=PartialDate(year=1911, month=4, day=1)),
        FuzzyDate(date1=PartialDate(year=1912, month=5, day=2)),
    )
    assert [c.child_id for c in first.children] == [kid.id]
    assert (second.partner1_id, second.partner2_id, second.kind) == (john.id, jane.id, "marriage")
    assert second.marriage_date == FuzzyDate(date1=PartialDate(year=1914, month=7, day=4))
    assert (second.marriage_place, second.end_date, second.children) == ("Ried", None, [])
    assert john.notes is None
    assert report.families == 2
    assert report.problems == [
        "Familie @F1@: erneute Heirat desselben Paares als eigene Familie angelegt "
        "(Kinder stehen bei der ersten Ehe)."
    ]


def test_family_kinds(session):
    report, _, families = run(
        session,
        *("0 @F1@ FAM", "1 HUSB @I1@", "1 MARR Y"),
        *("0 @F2@ FAM", "1 HUSB @I1@", "1 _SB_KIND partnership"),
        *("0 @F3@ FAM", "1 CHIL @I2@"),
        *("0 @F4@ FAM", "1 MARR Y"),
        *("0 @I1@ INDI", "0 @I2@ INDI"),
    )
    assert [f.kind for f in families] == ["marriage", "partnership", "unknown"]
    assert report.problems == ["Familie @F4@ ist leer – übersprungen."]


def test_partnership_start_and_end_from_own_export(session):
    _, _, (fam,) = run(
        session,
        "0 @I1@ INDI",
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 _SB_KIND partnership",
        *("1 EVEN", "2 TYPE Partnerschaft", "2 DATE AFT 2014", "2 PLAC Ried", "2 _SB_FIELD start"),
        *("1 EVEN", "2 TYPE Trennung", "2 DATE 2020", "2 _SB_FIELD end"),
    )
    assert fam.kind == "partnership"
    assert fam.marriage_date == FuzzyDate(qualifier="after", date1=PartialDate(year=2014))
    assert (fam.marriage_place, fam.end_date) == ("Ried", FuzzyDate(date1=PartialDate(year=2020)))


def test_family_details_go_to_partner_notes(session):
    _, (karl, hedwig, *_), _ = run(
        session,
        *FAMILY,
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 WIFE @I2@",
        "1 ENGA",
        "2 DATE 1944",
        "1 DIV Y",
        "1 NOTE Heirat im Krieg",
    )
    assert karl.notes.splitlines() == [
        "Verlobung (mit Hedwig Berger): 1944",
        "Scheidung (mit Hedwig Berger): Datum unbekannt",
        "Anmerkung (mit Hedwig Berger): Heirat im Krieg",
    ]
    assert hedwig.notes.splitlines()[0] == "Verlobung (mit Karl Berger): 1944"


def test_links_only_on_one_side_are_completed(session):
    # Manche Programme schreiben nur FAMS/FAMC an der Person oder nur HUSB/CHIL an der Familie.
    _, persons, (fam,) = run(session, *FAMILY, "0 @F1@ FAM")
    karl, hedwig, lena, paul = persons
    assert {fam.partner1_id, fam.partner2_id} == {karl.id, hedwig.id}
    assert [(c.child_id, c.relation) for c in fam.children] == [
        (lena.id, "birth"),
        (paul.id, "adopted"),
    ]


def test_child_relation_from_family_tree_maker_tags(session):
    _, (child,), (fam,) = run(
        session,
        "0 @I1@ INDI",
        "0 @F1@ FAM",
        "1 CHIL @I1@",
        "2 _FREL Adopted",
        "2 _MREL Adopted",
    )
    assert fam.children[0].relation == "adopted"


def test_void_pointer_means_no_reference(session):
    # 7.0: @VOID@ = „hier gibt es bewusst keinen Verweis“ (voidptr.ged) – kein Fehler
    report, (john,), (fam,) = run(
        session,
        "0 @I1@ INDI",
        "1 NAME John /Smith/",
        "1 FAMS @F1@",
        "1 FAMC @VOID@",
        "1 NOTE @VOID@",
        "1 SOUR @VOID@",
        "2 PAGE S. 3",
        "1 ALIA @VOID@",
        "1 OBJE @VOID@",
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 WIFE @VOID@",
        "1 CHIL @VOID@",
    )
    assert report.problems == [] and report.not_imported == []
    assert (fam.partner1_id, fam.partner2_id, fam.children) == (john.id, None, [])
    assert john.notes == "Quelle: S. 3"


# --- GEDCOM 7.0 (Plan 13, Schritt 3) --------------------------------------------------------


def test_shared_notes_like_notes(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "2 SNOTE @N1@",
        "1 SNOTE @N1@",
        "1 CHR",
        "2 SNOTE @N2@",
        "0 @N1@ SNOTE Geteilte Notiz",
        "0 @N2@ SNOTE Notiz zur Taufe",
    )
    assert p.notes == (
        "Geteilte Notiz\n\nAnmerkung zum Namen: Geteilte Notiz\nTaufe: Anmerkung: Notiz zur Taufe"
    )


def test_event_that_did_not_happen(session):
    report, (p,), (fam,) = run(
        session,
        "0 @I1@ INDI",
        "1 NO NATU",
        "2 DATE FROM 1700 TO 1800",
        "3 PHRASE laut Akte",
        "2 NOTE nie eingebürgert",
        "1 NO EMIG",
        "1 FAMS @F1@",
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 NO MARR",
    )
    assert fam.kind == "unknown"
    assert p.notes.splitlines() == [
        "Nicht stattgefunden: Einbürgerung, zwischen 1700 und 1800 („laut Akte“), "
        "Anmerkung: nie eingebürgert",
        "Nicht stattgefunden: Auswanderung",
        "Nicht stattgefunden (mit unbekanntem Partner): Hochzeit",
    ]
    assert report.in_notes["Nicht stattgefunden"] == 3


def test_external_ids(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 EXID KWCB-QX3",
        "2 TYPE https://www.familysearch.org/tree/person/",
        "1 EXID 456",
    )
    assert p.notes.splitlines() == [
        "Externe Kennung: KWCB-QX3 (https://www.familysearch.org/tree/person/)",
        "Externe Kennung: 456",
    ]


def test_associates_with_roles(session):
    _, (karl, _hans), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "1 ASSO @VOID@",
        "2 PHRASE Herr Stockdale",
        "2 ROLE FRIEND",
        "1 ASSO @I2@",
        "2 ROLE OTHER",
        "3 PHRASE Lehrherr",
        "1 DEAT",
        "2 ASSO @I2@",
        "3 ROLE WITN",
        "0 @I2@ INDI",
        "1 NAME Hans /Huber/",
    )
    assert karl.notes.splitlines() == [
        "Bezugsperson: Herr Stockdale (Freund)",
        "Bezugsperson: Hans Huber (Lehrherr)",
        "Tod: Bezugsperson: Hans Huber (Zeuge)",
    ]


def test_name_translations(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Иван /Петров/",
        "2 TRAN Ivan /Petrov/",
        "3 LANG en",
        "2 TRAN Iwan /Petrow/",
    )
    assert (p.given_names, p.surname) == ("Иван", "Петров")
    assert p.notes.splitlines() == [
        "Weiterer Name (Umschrift): Ivan Petrov (en)",
        "Weiterer Name (Umschrift): Iwan Petrow",
    ]


def test_place_coordinates_translations_and_contact_details(session):
    _, (p,), _ = run(
        session,
        "0 @I1@ INDI",
        "1 BIRT",
        "2 DATE 1900",
        "2 PLAC München",
        "3 MAP",
        "4 LATI N48.1372",
        "4 LONG E11.5755",
        "3 TRAN Munich",
        "4 LANG en",
        "2 PHON +49 89 1234",
        "2 SDATE 1900",
        "1 INIL",
        "2 DATE 1990",
        "2 TEMP SLAKE",
        "2 STAT COMPLETED",
    )
    assert p.birth_place == "München"
    # Koordinaten gehören seit Plan 19 zum Ort, nicht in die Anmerkungen
    assert (p.birth_place_ref.latitude, p.birth_place_ref.longitude) == (48.1372, 11.5755)
    assert p.notes.splitlines() == [
        "Geburt: Ort auch: Munich (en), Telefon: +49 89 1234",
        "HLT-Initiatorische Verordnung: 1990, Tempel: SLAKE, Status: COMPLETED",
    ]


def test_parent_link_details_of_gedcom7(session):
    _, (child, _f), (fam,) = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Lena /Berger/",
        "1 FAMC @F1@",
        "2 PEDI OTHER",
        "3 PHRASE Stiefkind",
        "2 STAT DISPROVEN",
        "0 @I2@ INDI",
        "1 NAME Karl /Berger/",
        "0 @F1@ FAM",
        "1 HUSB @I2@",
        "2 PHRASE Stiefvater",
        "1 CHIL @I1@",
        "1 CHIL @VOID@",
        "2 PHRASE ein früh verstorbenes Kind",
    )
    assert [c.relation for c in fam.children] == ["birth"]
    assert child.notes.splitlines() == [
        "Beziehung zu den Eltern: Stiefkind",
        "Verknüpfung zu den Eltern: widerlegt",
    ]
    assert _f.notes.splitlines() == [
        "Angabe (mit unbekanntem Partner): Ehemann: Stiefvater",
        "Angabe (mit unbekanntem Partner): Kind: ein früh verstorbenes Kind",
    ]


def test_broken_references_are_reported_not_fatal(session):
    report, persons, (fam,) = run(
        session, "0 @I1@ INDI", "0 @F1@ FAM", "1 HUSB @I9@", "1 CHIL @I1@", "1 CHIL @I1@"
    )
    assert fam.partner1_id is None
    assert [c.child_id for c in fam.children] == [persons[0].id]
    assert any("@I9@" in problem for problem in report.problems)


def test_cycles_are_cut_and_reported(session):
    report, _, families = run(
        session,
        "0 @I1@ INDI",
        "1 NAME A /X/",
        "0 @I2@ INDI",
        "1 NAME B /X/",
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 CHIL @I2@",
        "0 @F2@ FAM",
        "1 HUSB @I2@",
        "1 CHIL @I1@",
    )
    assert [len(f.children) for f in families] == [1, 0]
    assert any("Vorfahre von sich selbst" in problem for problem in report.problems)


def test_report_counts_and_source(session):
    report, _, _ = run(
        session,
        "1 SOUR FTM",
        "2 NAME Family Tree Maker",
        *FAMILY,
        "0 @F1@ FAM",
    )
    assert (report.persons, report.families) == (4, 1)
    assert report.source == "Family Tree Maker"
    assert report.encoding == "UTF-8"


# --- Rundreise -------------------------------------------------------------------------------


def _snapshot(session: Session):
    persons = list(session.scalars(select(Person).order_by(Person.id)))
    index = {p.id: i for i, p in enumerate(persons)}
    person_rows = [
        (
            p.given_names, p.surname, p.birth_name, p.title, p.sex,
            p.birth_date, p.birth_place, p.death_date, p.death_place,
            # "verstorben" folgt aus jedem Sterbe-Eintrag – gleiche Bedeutung wie living.py
            p.deceased or p.death_date is not None or bool(p.death_place),
            p.occupation, p.notes,
        )
        for p in persons
    ]  # fmt: skip
    family_rows = sorted(
        (
            sorted(index[pid] for pid in (f.partner1_id, f.partner2_id) if pid is not None),
            f.kind, f.marriage_date, f.marriage_place, f.end_date,
            [(index[c.child_id], c.relation) for c in f.children],
        )
        for f in list_families(session)
    )  # fmt: skip
    return person_rows, family_rows


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_round_trip_of_test_family_is_lossless(tmp_path, version):
    source = testfamily.build(tmp_path / "quelle")
    engine = make_engine(source.db_url)
    with Session(engine) as session:
        persons = list(session.scalars(select(Person).order_by(Person.id)))
        # Ohne photos=… keine Foto-Verweise; Fotos: test_gedcom_import_photos.py (Rundreise mit ZIP)
        text = export_gedcom(persons, list_families(session), version=version)
        for person in persons:
            person.photo_path = None  # nur für den Vergleich – die Fotos fehlen ja im Ziel
        expected = _snapshot(session)
    engine.dispose()

    target = tmp_path / "ziel"
    target.mkdir()
    url = f"sqlite:///{(target / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with Session(engine) as session:
        report = import_gedcom(session, read_gedcom(text.encode("utf-8")))
        session.commit()
        assert _snapshot(session) == expected
    engine.dispose()
    assert report.problems == [] and report.dates == []
    assert all("Datei" in line for line in report.not_imported)
    assert sum(report.in_notes.values()) == 0

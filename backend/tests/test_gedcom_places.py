"""Orte im GEDCOM-Export und -Import (Plan 19, Tranche E)."""

import time
from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Family, Person, Place
from stammbaum.db.session import make_engine
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom, format_coordinate
from stammbaum.services.gedcom_import import import_gedcom, parse_coordinate
from stammbaum.services.gedcom_read import read_gedcom


def run(session: Session, *lines: str):
    text = "\n".join(["0 HEAD", "1 CHAR UTF-8", *lines, "0 TRLR"]) + "\n"
    report = import_gedcom(session, read_gedcom(text.encode()))
    session.commit()
    persons = list(session.scalars(select(Person).order_by(Person.id)))
    return report, persons


def places_of(session: Session) -> dict[str, tuple]:
    return {
        p.name: (p.parish, p.latitude, p.longitude, p.note)
        for p in session.scalars(select(Place).order_by(Place.id))
    }


# --- Koordinaten lesen und schreiben ---------------------------------------------------------


def test_format_coordinate():
    assert format_coordinate(48.2107, "N", "S") == "N48.2107"
    assert format_coordinate(-13.5, "E", "W") == "W13.5"
    assert format_coordinate(0, "N", "S") == "N0"
    assert format_coordinate(19.83350049, "E", "W") == "E19.8335"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("N48.1372", 48.1372),
        ("S12,5", -12.5),
        (" n45 ", 45.0),
        ("-33.9", -33.9),
        ("+10", 10.0),
        ("90", 90.0),
        ("N90.0001", None),
        ("N9x", None),
        ("E10", None),  # falsche Himmelsrichtung für die Breite
        ("N", None),
        ("", None),
        ("N1e5", None),
        ("Nnan", None),
        ("N١٢", None),  # andere Ziffern als 0–9
        ("N" + "1" * 40, None),  # zu lang
    ],
)
def test_parse_latitude(text, expected):
    assert parse_coordinate(text, "N", "S", 90) == expected


def test_parse_longitude_range():
    assert parse_coordinate("W180", "E", "W", 180) == -180.0
    assert parse_coordinate("E180.5", "E", "W", 180) is None


# --- Export ----------------------------------------------------------------------------------


def _berger_with_places(client):
    karl = client.post(
        "/api/persons",
        json={
            "given_names": "Karl",
            "surname": "Berger",
            "birth_date": {"date1": {"year": 1850}},
            "birth_place": "Ried",
            "death_date": {"date1": {"year": 1920}},
            "death_place": "Novi Sad",
        },
    ).json()
    anna = client.post(
        "/api/persons",
        json={"given_names": "Anna", "surname": "Huber", "birth_date": {"date1": {"year": 1855}}},
    ).json()
    client.post(
        "/api/families",
        json={
            "partner1_id": karl["id"],
            "partner2_id": anna["id"],
            "kind": "marriage",
            "marriage_date": {"date1": {"year": 1875}},
            "marriage_place": "Ried",
        },
    )
    client.put(
        f"/api/places/{karl['birth_place_id']}",
        json={
            "name": "Ried",
            "parish": "St. Peter",
            "latitude": 48.2107,
            "longitude": 13.4889,
            "note": "Marktgemeinde\nim Innviertel",
        },
    )
    client.put(
        f"/api/places/{karl['death_place_id']}",
        json={"name": "Novi Sad", "latitude": 45.2671, "longitude": -19.8335},
    )


def _export(session, version="5.5.1", **options):
    persons = list(session.scalars(select(Person).order_by(Person.id)))
    return export_gedcom(persons, list_families(session), version=version, **options)


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_export_writes_place_details(client, session, version):
    _berger_with_places(client)
    lines = _export(session, version).splitlines()
    birth = lines.index("1 BIRT")
    assert lines[birth + 1 : birth + 11] == [
        "2 DATE 1850",
        "2 PLAC Ried",
        "3 MAP",
        "4 LATI N48.2107",
        "4 LONG E13.4889",
        "3 NOTE Kirchengemeinde: St. Peter",
        "3 _SB_PARISH St. Peter",
        "3 NOTE Marktgemeinde",
        "4 CONT im Innviertel",
        "1 DEAT",
    ]
    death = lines.index("1 DEAT")
    assert lines[death + 2 : death + 6] == [
        "2 PLAC Novi Sad",
        "3 MAP",
        "4 LATI N45.2671",
        "4 LONG W19.8335",
    ]
    marriage = lines.index("1 MARR")
    assert lines[marriage + 2 : marriage + 5] == ["2 PLAC Ried", "3 MAP", "4 LATI N48.2107"]


def test_anonymized_export_leaves_out_places_of_living(client, session):
    client.post(
        "/api/persons",
        json={
            "given_names": "Lena",
            "birth_date": {"date1": {"year": 2000}},
            "birth_place": "Ried",
        },
    )
    places = client.get("/api/places").json()
    client.put(
        f"/api/places/{places[0]['id']}",
        json={"name": "Ried", "parish": "Geheim-Pfarre", "note": "Geheime Notiz"},
    )
    text = _export(session, anonymize_living=True, today=date(2026, 11, 22))
    assert "Ried" not in text and "Geheim" not in text


# --- Rundreise -------------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_round_trip_keeps_places(client, session, tmp_path, version):
    _berger_with_places(client)
    expected = places_of(session)
    text = _export(session, version)

    url = f"sqlite:///{(tmp_path / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with Session(engine) as target:
        report = import_gedcom(target, read_gedcom(text.encode("utf-8")))
        target.commit()
        persons = list(target.scalars(select(Person).order_by(Person.id)))
        assert places_of(target) == expected
        assert all(not p.notes for p in persons)  # nichts in die Anmerkungen gerutscht
        family = target.scalar(select(Family))
        assert family.marriage_place == "Ried"
        assert persons[0].birth_place_id == family.marriage_place_id
    engine.dispose()
    assert report.problems == []
    assert sum(report.in_notes.values()) == 0


# --- Fremde Dateien --------------------------------------------------------------------------


def test_foreign_place_details(session):
    report, (p1, p2, _p3) = run(
        session,
        "0 @I1@ INDI",
        "1 BIRT",
        "2 PLAC Ried",
        "3 MAP",
        "4 LATI N48.21",
        "4 LONG E13.49",
        "3 NOTE Markt im Innviertel",
        "1 DEAT",
        "2 PLAC Ried",
        "3 MAP",
        "4 LATI N47",  # abweichend – erste Koordinaten bleiben
        "4 LONG E13",
        "3 NOTE Andere Notiz",
        "0 @I2@ INDI",
        "1 BIRT",
        "2 PLAC Ried",
        "3 MAP",
        "4 LATI N46",
        "4 LONG E12",
        "0 @I3@ INDI",
        "1 BIRT",
        "2 PLAC Linz",
        "3 MAP",
        "4 LATI N9x",
        "4 LONG E999",
    )
    assert places_of(session) == {
        "Ried": (None, 48.21, 13.49, "Markt im Innviertel"),
        "Linz": (None, None, None, None),
    }
    # Abweichende Notiz bleibt beim Ereignis; der Ort wird einmal im Bericht genannt
    assert p1.notes == "Tod: Anmerkung zum Ort: Andere Notiz"
    assert p2.notes is None
    assert report.problems == [
        "Ort Ried: abweichende Koordinaten in der Datei – die ersten wurden behalten.",
        "Ort Linz: unlesbare Koordinaten „N9x, E999“ (stehen in den Anmerkungen).",
    ]
    linz_person = session.scalars(select(Person).order_by(Person.id)).all()[2]
    assert linz_person.notes == "Geburt: Koordinaten: N9x, E999"


def test_place_details_of_other_events_stay_in_notes(session):
    """Taufe, Wohnort usw. haben keinen Ortsverweis – ihr PLAC bleibt Text wie bisher."""
    _, (p,) = run(
        session,
        "0 @I1@ INDI",
        "1 BAPM",
        "2 DATE 1850",
        "2 PLAC Ried",
        "3 MAP",
        "4 LATI N48.21",
        "4 LONG E13.49",
    )
    assert places_of(session) == {}
    assert p.notes == "Taufe: 1850 in Ried, Koordinaten: N48.21, E13.49"


def test_many_places_import_stays_fast(session):
    """Sicherheit (Punkt 2): viele Orte mit Koordinaten – Laufzeit bleibt linear."""
    lines = []
    for i in range(4000):
        j = i % 500  # jeder Ort kommt 8-mal vor, immer mit denselben Koordinaten
        lines += [f"0 @I{i}@ INDI", "1 BIRT", f"2 PLAC Ort {j}", "3 MAP"]
        lines += [f"4 LATI N{j % 90}.5", f"4 LONG E{j % 180}.25"]
    start = time.perf_counter()
    report, persons = run(session, *lines)
    assert time.perf_counter() - start < 10
    assert len(persons) == 4000 and len(places_of(session)) == 500
    assert report.problems == []

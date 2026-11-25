"""Rechercheaufgaben im GEDCOM-Export und -Import (Plan 20, Tranche E)."""

import time
from datetime import date, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Person, ResearchTask
from stammbaum.db.session import make_engine
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_read import read_gedcom
from stammbaum.services.research import list_tasks


def run(session: Session, *lines: str):
    text = "\n".join(["0 HEAD", "1 CHAR UTF-8", *lines, "0 TRLR"]) + "\n"
    report = import_gedcom(session, read_gedcom(text.encode()))
    session.commit()
    return report


def _export(session: Session, version: str = "5.5.1", **options) -> str:
    persons = list(session.scalars(select(Person).order_by(Person.id)))
    return export_gedcom(
        persons, list_families(session), version=version, tasks=list_tasks(session), **options
    )


def _rows(session: Session) -> list[tuple]:
    """Aufgaben ohne Ids – Person über den Vornamen, damit zwei Datenbanken vergleichbar sind."""
    names = {p.id: p.given_names for p in session.scalars(select(Person))}
    return sorted(
        (
            names.get(t.person_id, "") if t.person_id is not None else "",
            t.title,
            t.done,
            t.done_at,
            t.location,
            t.priority,
            t.note,
        )
        for t in session.scalars(select(ResearchTask))
    )


def _berger_with_tasks(client) -> None:
    karl = client.post(
        "/api/persons",
        json={"given_names": "Karl", "surname": "Berger", "birth_date": {"date1": {"year": 1850}}},
    ).json()
    tasks = [
        {
            "person_id": karl["id"],
            "title": "Taufbuch Ried @ 1850 prüfen",
            "location": "Matricula, Pfarre Ried",
            "priority": "high",
            "note": "Erste Zeile\nZweite Zeile",
        },
        {"person_id": karl["id"], "title": "Sterbeort klären", "priority": "low"},
        {"title": "Alle Volkszählungen 1900 sichten", "location": "Landesarchiv"},
    ]
    for task in tasks:
        client.post("/api/research", json=task)
    # eine erledigte Aufgabe (erledigt am = heute)
    done = client.post("/api/research", json={"person_id": karl["id"], "title": "Heirat"}).json()
    client.put(
        f"/api/research/{done['id']}",
        json={"person_id": karl["id"], "title": "Heirat", "done": True, "note": "gefunden"},
    )


# --- Export ----------------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_export_writes_tasks(client, session, version):
    _berger_with_tasks(client)
    lines = _export(session, version).splitlines()
    at = "@" if version == "7.0" else "@@"  # 7.0 maskiert nur ein @ am Anfang
    first = lines.index(f"1 _SB_TASK Taufbuch Ried {at} 1850 prüfen")
    assert lines[first + 1 : first + 5] == [
        "2 _SB_PRIO high",
        "2 _SB_WHERE Matricula, Pfarre Ried",
        "2 NOTE Erste Zeile",
        "3 CONT Zweite Zeile",
    ]
    assert lines[lines.index("1 _SB_TASK Sterbeort klären") + 1] == "2 _SB_PRIO low"
    heirat = lines.index("1 _SB_TASK Heirat")
    assert lines[heirat + 1 : heirat + 3] == [
        f"2 _SB_DONE {date.today().isoformat()}",
        "2 NOTE gefunden",
    ]
    general = next(i for i, line in enumerate(lines) if line.startswith("0 @T"))
    assert lines[general].endswith(" _SB_TASK Alle Volkszählungen 1900 sichten")
    assert lines[general + 1] == "1 _SB_WHERE Landesarchiv"
    assert lines[-1] == "0 TRLR"


def test_export_done_without_date(session):
    session.add(
        ResearchTask(
            title="Alt", done=True, done_at=None, priority="normal", created_at=datetime.now()
        )
    )
    session.commit()
    lines = _export(session).splitlines()
    general = next(i for i, line in enumerate(lines) if line.startswith("0 @T"))
    assert lines[general + 1] == "1 _SB_DONE Y"


def test_anonymized_export_leaves_out_tasks_of_living_and_general(client, session):
    _berger_with_tasks(client)
    lena = client.post(
        "/api/persons", json={"given_names": "Lena", "birth_date": {"date1": {"year": 2000}}}
    ).json()
    client.post("/api/research", json={"person_id": lena["id"], "title": "Geheim Lena"})
    text = _export(session, anonymize_living=True, today=date(2026, 11, 25))
    assert "Geheim" not in text
    assert "Volkszählungen" not in text and "0 @T" not in text
    assert "1 _SB_TASK Sterbeort klären" in text  # Verstorbene behalten ihre Aufgaben


# --- Rundreise -------------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_round_trip_keeps_tasks(client, session, tmp_path, version):
    _berger_with_tasks(client)
    expected = _rows(session)
    text = _export(session, version)

    url = f"sqlite:///{(tmp_path / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with Session(engine) as target:
        report = import_gedcom(target, read_gedcom(text.encode("utf-8")))
        target.commit()
        assert _rows(target) == expected
        persons = list(target.scalars(select(Person)))
        assert all(not p.notes for p in persons)  # nichts in die Anmerkungen gerutscht
        # Reihenfolge der Anzeige bleibt (offen vor erledigt, Priorität)
        assert [t.title for t in list_tasks(target)][:2] == [
            "Taufbuch Ried @ 1850 prüfen",
            "Alle Volkszählungen 1900 sichten",
        ]
    engine.dispose()
    assert report.tasks == 4
    assert report.problems == [] and report.not_imported == []
    assert sum(report.in_notes.values()) == 0


# --- Fremde Dateien --------------------------------------------------------------------------


def test_foreign_task_values(session):
    long_title = "T" * 350
    report = run(
        session,
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "1 _SB_TASK   Kirchenbuch   suchen ",
        "2 _SB_PRIO HIGH",
        "2 _SB_DONE 31.12.1999",
        "1 _SB_TASK Zweite",
        "2 _SB_PRIO dringend",
        "2 _SB_DONE Y",
        "2 NOTE @N1@",
        "1 _SB_TASK",
        "2 NOTE Aufgabe ohne Titel",
        f"1 _SB_TASK {long_title}",
        "2 _SB_DONE 2026-02-30",
        "0 @N1@ NOTE Geteilte Notiz",
        "0 @T1@ _SB_TASK Allgemein",
        "1 _SB_WHERE " + "W" * 320,
    )
    tasks = {t.title[:10]: t for t in session.scalars(select(ResearchTask))}
    first = tasks["Kirchenbuc"]
    assert (first.title, first.priority, first.done, first.done_at) == (
        "Kirchenbuch suchen",
        "high",
        True,
        None,
    )
    second = tasks["Zweite"]
    assert (second.priority, second.done, second.done_at, second.note) == (
        "normal",
        True,
        None,
        "Geteilte Notiz",
    )
    long = tasks["TTTTTTTTTT"]
    assert len(long.title) == 300 and long.title.endswith("…")
    assert long.note == long_title  # voller Titel in der Notiz
    general = tasks["Allgemein"]
    assert general.person_id is None
    assert len(general.location) == 300
    assert general.note == "Wo suchen: " + "W" * 320
    assert report.tasks == 4
    assert report.not_imported == ["Karl Berger: Rechercheaufgabe ohne Titel"]
    assert report.problems == [
        "Karl Berger: Rechercheaufgabe „Kirchenbuch suchen“ – Datum „31.12.1999“ unlesbar, "
        "als erledigt ohne Datum übernommen.",
        f"Karl Berger: Rechercheaufgabe „{long.title}“ – Datum „2026-02-30“ unlesbar, "
        "als erledigt ohne Datum übernommen.",
    ]
    karl = session.scalar(select(Person))
    assert karl.notes is None


def test_overlong_task_note_is_cut(session):
    run(session, "0 @T1@ _SB_TASK Lang", "1 NOTE " + "x" * 6000)
    task = session.scalar(select(ResearchTask))
    assert len(task.note) == 5000 and task.note.endswith("…")


def test_many_tasks_import_stays_fast(session):
    """Sicherheit (Punkt 2): viele Aufgaben – Laufzeit bleibt linear."""
    lines = []
    for i in range(4000):
        lines += [
            f"0 @I{i}@ INDI",
            f"1 _SB_TASK Aufgabe {i}",
            "2 _SB_PRIO low",
            "2 _SB_WHERE Archiv",
        ]
        lines += ["2 _SB_DONE 2026-01-01", "2 NOTE Notiz"]
    start = time.perf_counter()
    report = run(session, *lines)
    assert time.perf_counter() - start < 10
    assert report.tasks == 4000 and report.problems == []

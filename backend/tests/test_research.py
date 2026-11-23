"""Rechercheaufgaben (Plan 20, Tranche A): Datenmodell und Schnittstelle."""

from datetime import date

import pytest


def _task(client, **fields):
    response = client.post("/api/research", json={"title": "Taufe suchen", **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_task_for_person(client, make_person):
    pid = make_person("Karl", "Berger")
    task = _task(
        client,
        person_id=pid,
        title="  Taufe in Ried suchen ",
        location=" Matricula, Ried ",
        priority="high",
        note="Pate unbekannt",
    )
    assert task["person_id"] == pid
    assert task["person_name"] == "Karl Berger"
    assert task["title"] == "Taufe in Ried suchen"
    assert task["location"] == "Matricula, Ried"
    assert task["priority"] == "high"
    assert task["note"] == "Pate unbekannt"
    assert task["done"] is False and task["done_at"] is None
    assert task["created_at"]


def test_create_general_task_with_defaults(client):
    task = _task(client, location="   ", note="")
    assert task["person_id"] is None and task["person_name"] is None
    assert task["priority"] == "normal"
    assert task["location"] is None and task["note"] is None  # leere Texte → None


def test_task_done_on_create_gets_date(client):
    task = _task(client, done=True)
    assert task["done"] is True
    assert task["done_at"] == date.today().isoformat()


@pytest.mark.parametrize(
    "fields",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 301},
        {"location": "x" * 301},
        {"note": "x" * 5001},
        {"priority": "dringend"},
        {"title": None},
    ],
)
def test_invalid_input_is_rejected(client, fields):
    response = client.post("/api/research", json={"title": "Aufgabe", **fields})
    assert response.status_code == 422


def test_length_limits_are_inclusive(client):
    task = _task(client, title="x" * 300, location="y" * 300, note="z" * 5000)
    assert len(task["title"]) == 300


def test_unknown_person_is_rejected(client):
    response = client.post("/api/research", json={"title": "A", "person_id": 999})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_person"


def test_update_sets_and_clears_done_at(client):
    task = _task(client)
    done = client.put(f"/api/research/{task['id']}", json={"title": "Taufe suchen", "done": True})
    assert done.status_code == 200, done.text
    assert done.json()["done_at"] == date.today().isoformat()
    # nochmals „erledigt“ speichern lässt das Datum stehen
    again = client.put(
        f"/api/research/{task['id']}", json={"title": "Taufe gefunden", "done": True}
    ).json()
    assert again["done_at"] == date.today().isoformat() and again["title"] == "Taufe gefunden"
    reopened = client.put(f"/api/research/{task['id']}", json={"title": "x", "done": False})
    assert reopened.json()["done"] is False and reopened.json()["done_at"] is None


def test_done_at_from_client_is_ignored(client):
    """Das Datum setzt nur das Programm – ein mitgeschicktes Feld ändert nichts."""
    task = client.post(
        "/api/research", json={"title": "A", "done": True, "done_at": "1999-01-01"}
    ).json()
    assert task["done_at"] == date.today().isoformat()


def test_update_can_move_task_to_other_person_or_general(client, make_person):
    a, b = make_person("A"), make_person("B")
    task = _task(client, person_id=a)
    moved = client.put(f"/api/research/{task['id']}", json={"title": "T", "person_id": b}).json()
    assert moved["person_id"] == b
    general = client.put(f"/api/research/{task['id']}", json={"title": "T"}).json()
    assert general["person_id"] is None


def test_get_update_delete_unknown_task(client):
    assert client.get("/api/research/99").status_code == 404
    assert client.put("/api/research/99", json={"title": "x"}).status_code == 404
    assert client.delete("/api/research/99").status_code == 404


def test_delete_task(client):
    task = _task(client)
    assert client.delete(f"/api/research/{task['id']}").status_code == 204
    assert client.get("/api/research").json() == []


def test_sorting_open_first_then_priority_then_created(client):
    low = _task(client, title="niedrig", priority="low")
    normal = _task(client, title="normal")
    high = _task(client, title="hoch", priority="high")
    done_high = _task(client, title="erledigt", priority="high", done=True)
    normal2 = _task(client, title="normal 2")
    titles = [t["title"] for t in client.get("/api/research").json()]
    assert titles == ["hoch", "normal", "normal 2", "niedrig", "erledigt"]
    assert {low["id"], normal["id"], high["id"], done_high["id"], normal2["id"]}


def test_filter_open(client):
    _task(client, title="offen")
    _task(client, title="fertig", done=True)
    assert [t["title"] for t in client.get("/api/research?open=true").json()] == ["offen"]
    assert len(client.get("/api/research?open=false").json()) == 2  # false = kein Filter
    assert len(client.get("/api/research").json()) == 2


def test_tasks_of_person(client, make_person):
    a, b = make_person("A"), make_person("B")
    _task(client, person_id=a, title="a1")
    _task(client, person_id=b, title="b1")
    _task(client, title="allgemein")
    assert [t["title"] for t in client.get(f"/api/persons/{a}/research").json()] == ["a1"]
    assert client.get("/api/persons/999/research").status_code == 404


def test_open_tasks_in_tree(client, make_person):
    a, b = make_person("A"), make_person("B")
    _task(client, person_id=a)
    _task(client, person_id=a, priority="low")
    _task(client, person_id=a, done=True)  # erledigte zählen nicht
    _task(client)  # allgemeine auch nicht
    persons = {p["id"]: p for p in client.get("/api/tree").json()["persons"]}
    assert persons[a]["open_tasks"] == 2
    assert persons[b]["open_tasks"] == 0
    # auch die Einzelabfrage einer Person liefert die Zahl
    assert client.get(f"/api/persons/{a}").json()["open_tasks"] == 2


def test_deleting_person_deletes_its_tasks_only(client, make_person):
    a = make_person("A")
    _task(client, person_id=a, title="weg")
    _task(client, title="bleibt")
    response = client.post("/api/persons/delete", json={"person_ids": [a]})
    assert response.status_code == 200, response.text
    assert [t["title"] for t in client.get("/api/research").json()] == ["bleibt"]


def test_person_input_cannot_set_open_tasks(client, make_person):
    a = make_person("A")
    response = client.put(f"/api/persons/{a}", json={"given_names": "A", "open_tasks": 5})
    assert response.status_code == 200
    assert response.json()["open_tasks"] == 0


def test_research_api_is_protected(client):
    """Sicherheit (Punkt 1): ohne Sitzung oder Pflicht-Header kein Zugriff."""
    from apiclient import anonymous_client

    from stammbaum.security import APP_HEADER

    assert anonymous_client(client.app).get("/api/research").status_code == 401
    assert anonymous_client(client.app).get("/api/persons/1/research").status_code == 401
    client.headers.pop(APP_HEADER)
    assert client.post("/api/research", json={"title": "A"}).status_code == 403
    assert client.get("/api/research").json() == []

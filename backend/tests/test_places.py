"""Orte als eigene Einträge (Plan 19, Tranche A): Person/Familie verweisen auf Orte."""

from sqlalchemy import select

from stammbaum.db.models import Person, Place
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_read import read_gedcom


def _places(session):
    return [(p.name, p.name_key) for p in session.scalars(select(Place).order_by(Place.id))]


def test_new_place_name_creates_place(client, session):
    response = client.post(
        "/api/persons", json={"given_names": "A", "birth_place": " Ried  im Innkreis "}
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["birth_place"] == "Ried im Innkreis"
    assert body["birth_place_id"] is not None
    assert body["death_place"] is None and body["death_place_id"] is None
    assert _places(session) == [("Ried im Innkreis", "ried im innkreis")]


def test_same_name_in_other_spelling_uses_existing_place(client, session):
    first = client.post("/api/persons", json={"birth_place": "München"}).json()
    second = client.post("/api/persons", json={"death_place": "  münchen"}).json()
    assert second["death_place_id"] == first["birth_place_id"]
    assert second["death_place"] == "München"  # Schreibweise des vorhandenen Orts bleibt
    assert _places(session) == [("München", "münchen")]


def test_clearing_place_keeps_the_place(client, session):
    person = client.post("/api/persons", json={"birth_place": "Linz"}).json()
    response = client.put(f"/api/persons/{person['id']}", json={"birth_place": "   "})
    assert response.status_code == 200
    assert (response.json()["birth_place"], response.json()["birth_place_id"]) == (None, None)
    assert _places(session) == [("Linz", "linz")]  # ungenutzte Orte bleiben erhalten


def test_changing_place_text_points_to_other_place(client, session):
    person = client.post("/api/persons", json={"birth_place": "Linz"}).json()
    changed = client.put(f"/api/persons/{person['id']}", json={"birth_place": "Wels"}).json()
    assert changed["birth_place"] == "Wels"
    assert changed["birth_place_id"] != person["birth_place_id"]
    assert [name for name, _ in _places(session)] == ["Linz", "Wels"]


def test_place_name_too_long_is_rejected(client):
    response = client.post("/api/persons", json={"birth_place": "x" * 201})
    assert response.status_code == 422
    assert client.post("/api/persons", json={"birth_place": "x" * 200}).status_code == 201


def test_family_marriage_place(client, make_person):
    a, b = make_person("A"), make_person("B")
    person = client.post("/api/persons", json={"birth_place": "Ried"}).json()
    response = client.post(
        "/api/families",
        json={"partner1_id": a, "partner2_id": b, "kind": "marriage", "marriage_place": "RIED"},
    )
    assert response.status_code == 201, response.text
    family = response.json()
    assert family["marriage_place"] == "Ried"
    assert family["marriage_place_id"] == person["birth_place_id"]

    cleared = client.put(
        f"/api/families/{family['id']}", json={"partner1_id": a, "partner2_id": b}
    ).json()
    assert (cleared["marriage_place"], cleared["marriage_place_id"]) == (None, None)


def test_tree_delivers_place_names_and_ids(client):
    person = client.post("/api/persons", json={"birth_place": "Ried", "death_place": "Linz"}).json()
    (tree_person,) = client.get("/api/tree").json()["persons"]
    assert (tree_person["birth_place"], tree_person["death_place"]) == ("Ried", "Linz")
    assert tree_person["birth_place_id"] == person["birth_place_id"]


def test_gedcom_import_merges_equal_place_names(session):
    lines = [
        "0 HEAD", "1 CHAR UTF-8",
        "0 @I1@ INDI", "1 BIRT", "2 PLAC Ried",
        "0 @I2@ INDI", "1 BIRT", "2 PLAC ried", "1 DEAT", "2 PLAC Linz",
        "0 @I3@ INDI",
        "0 @F1@ FAM", "1 HUSB @I1@", "1 WIFE @I2@", "1 MARR", "2 PLAC  RIED ",
        "0 TRLR",
    ]  # fmt: skip
    import_gedcom(session, read_gedcom(("\n".join(lines) + "\n").encode()))
    session.commit()
    assert [name for name, _ in _places(session)] == ["Ried", "Linz"]
    p1, p2, p3 = session.scalars(select(Person).order_by(Person.id))
    assert p1.birth_place_id == p2.birth_place_id
    assert (p2.death_place, p3.birth_place, p3.birth_place_id) == ("Linz", None, None)

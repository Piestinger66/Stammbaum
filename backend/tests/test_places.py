"""Orte als eigene Einträge (Plan 19, Tranche A): Person/Familie verweisen auf Orte."""

import pytest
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


# --- Ortsverzeichnis (Tranche B) --------------------------------------------------------


def _place(client, name="Ried", **fields):
    response = client.post("/api/places", json={"name": name, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_read_update_place(client):
    place = _place(client, " Ried  im Innkreis ", parish=" St. Peter ", note="Markt")
    assert place["name"] == "Ried im Innkreis"
    assert (place["parish"], place["note"], place["uses"]) == ("St. Peter", "Markt", 0)
    assert (place["latitude"], place["longitude"]) == (None, None)

    changed = client.put(
        f"/api/places/{place['id']}",
        json={"name": "Ried", "parish": "", "latitude": 48.21, "longitude": 13.49},
    ).json()
    assert (changed["name"], changed["parish"], changed["note"]) == ("Ried", None, None)
    assert (changed["latitude"], changed["longitude"]) == (48.21, 13.49)
    assert client.get(f"/api/places/{place['id']}").json() == changed


def test_list_is_sorted_by_name_with_uses(client):
    client.post("/api/persons", json={"birth_place": "linz", "death_place": "Linz"})
    _place(client, "Wels")
    _place(client, "Aurach")
    listed = [(p["name"], p["uses"]) for p in client.get("/api/places").json()]
    assert listed == [("Aurach", 0), ("linz", 2), ("Wels", 0)]


@pytest.mark.parametrize(
    "fields",
    [
        {"name": "   "},
        {"name": "x" * 201},
        {"name": "A", "latitude": 90.0001, "longitude": 0},
        {"name": "A", "latitude": 0, "longitude": -180.5},
        {"name": "A", "latitude": 10},
        {"name": "A", "longitude": 10},
        {"name": "A", "latitude": "NaN", "longitude": 1},
        {"name": "A", "latitude": 1, "longitude": "Infinity"},
        {"name": "A", "parish": "x" * 301},
    ],
)
def test_invalid_place_is_rejected(client, fields):
    assert client.post("/api/places", json=fields).status_code == 422


def test_coordinate_limits_are_allowed(client):
    place = _place(client, "Rand", latitude=-90, longitude=180)
    assert (place["latitude"], place["longitude"]) == (-90, 180)


def test_duplicate_name_is_rejected(client):
    ried = _place(client, "Ried")
    response = client.post("/api/places", json={"name": "RIED"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "place_exists"
    linz = _place(client, "Linz")
    clash = client.put(f"/api/places/{linz['id']}", json={"name": "ried"})
    assert clash.json()["detail"]["code"] == "place_exists"
    # Eigene Schreibweise ändern geht
    assert client.put(f"/api/places/{ried['id']}", json={"name": "RIED"}).status_code == 200


def test_rename_shows_everywhere(client, make_person):
    person = client.post("/api/persons", json={"birth_place": "Muenchen"}).json()
    client.put(f"/api/places/{person['birth_place_id']}", json={"name": "München"})
    assert client.get(f"/api/persons/{person['id']}").json()["birth_place"] == "München"
    # Ein neuer Eintrag „München“ trifft jetzt den umbenannten Ort
    other = client.post("/api/persons", json={"death_place": "münchen"}).json()
    assert other["death_place_id"] == person["birth_place_id"]


def test_delete_only_unused_place(client):
    person = client.post("/api/persons", json={"birth_place": "Ried"}).json()
    place_id = person["birth_place_id"]
    response = client.delete(f"/api/places/{place_id}")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "place_in_use"

    client.put(f"/api/persons/{person['id']}", json={})
    assert client.delete(f"/api/places/{place_id}").status_code == 204
    assert client.get(f"/api/places/{place_id}").status_code == 404


def test_uses_lists_persons_and_families(client, make_person):
    karl = client.post(
        "/api/persons",
        json={
            "given_names": "Karl",
            "surname": "Berger",
            "birth_place": "Ried",
            "death_place": "Ried",
        },
    ).json()
    anna = make_person("Anna", "Huber")
    client.post(
        "/api/families",
        json={"partner1_id": karl["id"], "partner2_id": anna, "marriage_place": "Ried"},
    )
    uses = client.get(f"/api/places/{karl['birth_place_id']}/uses").json()
    assert [(u["person_id"], u["family_id"], u["fact"]) for u in uses] == [
        (karl["id"], None, "birth"),
        (karl["id"], None, "death"),
        (None, uses[2]["family_id"], "marriage"),
    ]
    assert uses[0]["owner_name"] == "Karl Berger"
    assert "Karl Berger" in uses[2]["owner_name"] and "Anna Huber" in uses[2]["owner_name"]
    assert client.get("/api/places/999/uses").status_code == 404


def test_merge_moves_uses_and_fills_empty_fields(client, make_person):
    a = client.post(
        "/api/persons", json={"birth_place": "Muenchen", "death_place": "München"}
    ).json()
    b = make_person("B")
    family = client.post(
        "/api/families",
        json={"partner1_id": a["id"], "partner2_id": b, "marriage_place": "Muenchen"},
    ).json()
    source_id, target_id = a["birth_place_id"], a["death_place_id"]
    client.put(
        f"/api/places/{source_id}",
        json={
            "name": "Muenchen",
            "parish": "St. Peter",
            "latitude": 48.1,
            "longitude": 11.6,
            "note": "alt",
        },
    )
    client.put(f"/api/places/{target_id}", json={"name": "München", "note": "Hauptstadt"})

    response = client.post(f"/api/places/{source_id}/merge", json={"into": target_id})
    assert response.status_code == 200, response.text
    merged = response.json()
    assert (merged["id"], merged["name"], merged["uses"]) == (target_id, "München", 3)
    assert (merged["parish"], merged["latitude"], merged["longitude"]) == ("St. Peter", 48.1, 11.6)
    assert merged["note"] == "Hauptstadt"  # vorhandene Angaben des Ziels bleiben

    assert client.get(f"/api/places/{source_id}").status_code == 404
    person = client.get(f"/api/persons/{a['id']}").json()
    assert (person["birth_place"], person["birth_place_id"]) == ("München", target_id)
    fam = client.get(f"/api/families/{family['id']}").json()
    assert (fam["marriage_place"], fam["marriage_place_id"]) == ("München", target_id)


def test_merge_errors(client):
    ried = _place(client, "Ried")
    response = client.post(f"/api/places/{ried['id']}/merge", json={"into": ried["id"]})
    assert response.json()["detail"]["code"] == "merge_self"
    assert client.post(f"/api/places/{ried['id']}/merge", json={"into": 999}).status_code == 404
    assert client.post("/api/places/999/merge", json={"into": ried["id"]}).status_code == 404
    assert client.get(f"/api/places/{ried['id']}").status_code == 200  # nichts verändert


def test_places_api_is_protected(client):
    """Sicherheit (Punkt 1): ohne Pflicht-Header oder Sitzung kein Zugriff."""
    from apiclient import anonymous_client

    from stammbaum.security import APP_HEADER

    assert anonymous_client(client.app).get("/api/places").status_code == 401
    client.headers.pop(APP_HEADER)
    response = client.post("/api/places", json={"name": "Ried"})
    assert response.status_code == 403
    assert client.get("/api/places").json() == []


def test_merge_creates_backup_first(client, tree_paths):
    a, b = _place(client, "Muenchen"), _place(client, "München")
    client.post(f"/api/places/{a['id']}/merge", json={"into": b["id"]})
    backups = [p.name for p in tree_paths.backup_dir.iterdir()]
    assert len(backups) == 1 and backups[0].endswith("-vor-zusammenfuehren.zip")


def test_failed_merge_creates_no_backup(client, tree_paths):
    a = _place(client, "Ried")
    assert client.post(f"/api/places/{a['id']}/merge", json={"into": 999}).status_code == 404
    assert not tree_paths.backup_dir.exists() or not any(tree_paths.backup_dir.iterdir())

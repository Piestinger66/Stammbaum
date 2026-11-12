def create_family(client, **payload):
    return client.post("/api/families", json=payload)


def test_create_family_with_children(client, make_person):
    father, mother = make_person("Johann"), make_person("Maria")
    first, second = make_person("Karl"), make_person("Elisabeth")
    response = create_family(
        client,
        partner1_id=father,
        partner2_id=mother,
        kind="marriage",
        marriage_date={"date1": {"year": 1914, "month": 2, "day": 10}},
        children=[{"child_id": first}, {"child_id": second, "relation": "adopted"}],
    )
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "marriage"
    assert body["children"] == [
        {"child_id": first, "relation": "birth"},
        {"child_id": second, "relation": "adopted"},
    ]


def test_same_partner_twice_is_rejected(client, make_person):
    person = make_person()
    assert create_family(client, partner1_id=person, partner2_id=person).status_code == 422


def test_duplicate_child_is_rejected(client, make_person):
    child = make_person()
    response = create_family(client, children=[{"child_id": child}, {"child_id": child}])
    assert response.status_code == 422


def test_unknown_person_is_rejected(client):
    response = create_family(client, partner1_id=999)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_person"


def test_ancestor_as_child_is_rejected(client, make_person):
    grandpa, father = make_person("Opa"), make_person("Vater")
    create_family(client, partner1_id=grandpa, children=[{"child_id": father}])
    response = create_family(client, partner1_id=father, children=[{"child_id": grandpa}])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "cycle"


def test_own_child_is_rejected(client, make_person):
    person = make_person()
    response = create_family(client, partner1_id=person, children=[{"child_id": person}])
    assert response.json()["detail"]["code"] == "cycle"


def test_update_replaces_children(client, make_person):
    father, a, b = make_person("Vater"), make_person("A"), make_person("B")
    family_id = create_family(client, partner1_id=father, children=[{"child_id": a}]).json()["id"]
    # Kind A bleibt (gleicher Schlüssel), B kommt dazu – darf keinen Schlüsselkonflikt auslösen.
    response = client.put(
        f"/api/families/{family_id}",
        json={"partner1_id": father, "children": [{"child_id": b}, {"child_id": a}]},
    )
    assert response.status_code == 200
    assert [c["child_id"] for c in response.json()["children"]] == [b, a]


def test_delete_family_keeps_persons(client, make_person):
    father = make_person()
    family_id = create_family(client, partner1_id=father).json()["id"]
    assert client.delete(f"/api/families/{family_id}").status_code == 204
    assert client.get(f"/api/families/{family_id}").status_code == 404
    assert client.get(f"/api/persons/{father}").status_code == 200


def test_deleting_person_updates_family(client, make_person):
    father, mother = make_person("Vater"), make_person("Mutter")
    child = make_person("Kind")
    family_id = create_family(
        client, partner1_id=father, partner2_id=mother, children=[{"child_id": child}]
    ).json()["id"]
    client.delete(f"/api/persons/{father}")
    client.delete(f"/api/persons/{child}")
    body = client.get(f"/api/families/{family_id}").json()
    assert body["partner1_id"] is None
    assert body["partner2_id"] == mother
    assert body["children"] == []


def test_cycle_message_names_the_person(client, make_person):
    grandpa = make_person("Otto", "Berger")
    father = make_person("Karl", "Berger")
    create_family(client, partner1_id=grandpa, children=[{"child_id": father}])
    response = create_family(client, partner1_id=father, children=[{"child_id": grandpa}])
    assert response.json()["detail"]["message"] == (
        "Unmöglich: Otto Berger wäre damit Vorfahre von sich selbst."
    )


def test_cycle_message_without_name(client, make_person):
    person = make_person("", "")
    response = create_family(client, partner1_id=person, children=[{"child_id": person}])
    assert response.json()["detail"]["message"] == (
        "Unmöglich: Unbenannt wäre damit Vorfahre von sich selbst."
    )

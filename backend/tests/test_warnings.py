def year(y, qualifier="exact"):
    return {"qualifier": qualifier, "date1": {"year": y}}


def test_death_before_birth_is_reported(client):
    response = client.post(
        "/api/persons", json={"birth_date": year(1900), "death_date": year(1899)}
    )
    assert response.status_code == 201  # Warnung, kein Fehler
    assert [w["code"] for w in response.json()["warnings"]] == ["death_before_birth"]


def test_overlapping_fuzzy_dates_give_no_warning(client):
    response = client.post(
        "/api/persons",
        json={"birth_date": year(1890), "death_date": {"date1": {"year": 1890, "month": 5}}},
    )
    assert response.json()["warnings"] == []


def test_parent_too_young_on_family_and_both_persons(client, make_person):
    father = make_person("Vater", birth_date=year(1900))
    child = make_person("Kind", birth_date=year(1905))
    family = client.post(
        "/api/families", json={"partner1_id": father, "children": [{"child_id": child}]}
    ).json()
    assert [w["code"] for w in family["warnings"]] == ["parent_too_young"]

    for person_id in (father, child):
        warnings = client.get(f"/api/persons/{person_id}").json()["warnings"]
        assert [w["code"] for w in warnings] == ["parent_too_young"]


def test_unrelated_persons_get_no_family_warnings(client, make_person):
    make_person("Vater", birth_date=year(1900))
    other = make_person("Andere", birth_date=year(1905))
    assert client.get(f"/api/persons/{other}").json()["warnings"] == []

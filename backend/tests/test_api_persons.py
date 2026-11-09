ABOUT_1890 = {"qualifier": "about", "date1": {"year": 1890}}


def test_create_person(client):
    response = client.post(
        "/api/persons",
        json={
            "given_names": "Johann",
            "surname": "Berger",
            "sex": "M",
            "birth_date": ABOUT_1890,
            "birth_place": "Hollenbach",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["given_names"] == "Johann"
    assert body["birth_date"]["qualifier"] == "about"
    assert body["birth_date"]["date1"]["year"] == 1890
    assert body["warnings"] == []


def test_invalid_date_is_rejected(client):
    response = client.post(
        "/api/persons",
        json={"given_names": "X", "birth_date": {"date1": {"year": 1927, "month": 2, "day": 29}}},
    )
    assert response.status_code == 422


def test_invalid_sex_is_rejected(client):
    assert client.post("/api/persons", json={"sex": "Q"}).status_code == 422


def test_get_unknown_person_returns_404(client):
    response = client.get("/api/persons/999")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_update_person_replaces_fields(client, make_person):
    person_id = make_person("Johann", "Berger", occupation="Landwirt")
    response = client.put(f"/api/persons/{person_id}", json={"given_names": "Johann Georg"})
    assert response.status_code == 200
    body = response.json()
    assert body["given_names"] == "Johann Georg"
    assert body["surname"] == ""  # PUT ersetzt den kompletten Datensatz
    assert body["occupation"] is None


def test_delete_person(client, make_person):
    person_id = make_person()
    assert client.delete(f"/api/persons/{person_id}").status_code == 204
    assert client.get(f"/api/persons/{person_id}").status_code == 404


def test_list_persons_ordered_by_id(client, make_person):
    first = make_person("A")
    second = make_person("B")
    ids = [p["id"] for p in client.get("/api/persons").json()]
    assert ids == [first, second]

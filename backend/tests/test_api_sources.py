"""Quellen und Belege (Plan 18, Tranche A)."""

import pytest


def make_source(client, title="Taufbuch Graz-St. Andrä 1915–1925", **fields):
    response = client.post("/api/sources", json={"title": title, **fields})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def cite(client, **payload):
    return client.post("/api/citations", json=payload)


@pytest.fixture
def family(client, make_person):
    a, b = make_person("Karl"), make_person("Hedwig")
    response = client.post(
        "/api/families", json={"partner1_id": a, "partner2_id": b, "kind": "marriage"}
    )
    assert response.status_code == 201
    return response.json()["id"]


# --- Quellen ---------------------------------------------------------------------------


def test_source_create_read_update(client):
    source_id = make_source(
        client,
        author="Pfarre St. Andrä",
        repository="Diözesanarchiv Graz",
        call_number="Tb 12",
        url="https://data.matricula-online.eu/de/oesterreich/graz-seckau/",
        note="online",
    )
    body = client.get(f"/api/sources/{source_id}").json()
    assert body["repository"] == "Diözesanarchiv Graz"
    assert body["uses"] == 0

    response = client.put(f"/api/sources/{source_id}", json={"title": "Taufbuch neu"})
    assert response.status_code == 200
    assert response.json()["title"] == "Taufbuch neu"
    assert response.json()["author"] is None


def test_source_list_sorted_by_title(client):
    make_source(client, "b Quelle")
    make_source(client, "A Quelle")
    titles = [s["title"] for s in client.get("/api/sources").json()]
    assert titles == ["A Quelle", "b Quelle"]


@pytest.mark.parametrize("title", ["", "   "])
def test_source_needs_title(client, title):
    assert client.post("/api/sources", json={"title": title}).status_code == 422


@pytest.mark.parametrize(
    "url", ["javascript:alert(1)", "file:///C:/Windows", "ftp://x", "www.example.org"]
)
def test_source_url_must_be_http(client, url):
    assert client.post("/api/sources", json={"title": "Q", "url": url}).status_code == 422


def test_source_empty_url_is_none(client):
    source_id = make_source(client, url="  ")
    assert client.get(f"/api/sources/{source_id}").json()["url"] is None


def test_source_title_length_limited(client):
    assert client.post("/api/sources", json={"title": "x" * 301}).status_code == 422


# --- Belege ----------------------------------------------------------------------------


def test_citation_on_person_and_family(client, make_person, family):
    person = make_person()
    source = make_source(client)
    response = cite(client, source_id=source, person_id=person, fact="birth", page="S. 47, Nr. 112")
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["fact"] == "birth"
    assert body["source_title"] == "Taufbuch Graz-St. Andrä 1915–1925"
    assert body["family_id"] is None

    assert cite(client, source_id=source, family_id=family, fact="marriage").status_code == 201

    listed = client.get(f"/api/persons/{person}/citations").json()
    assert [c["page"] for c in listed] == ["S. 47, Nr. 112"]
    assert [c["fact"] for c in client.get(f"/api/families/{family}/citations").json()] == [
        "marriage"
    ]


def test_citation_update_and_delete(client, make_person):
    person = make_person()
    source, other = make_source(client), make_source(client, "Heimatschein")
    citation = cite(client, source_id=source, person_id=person, fact="death").json()["id"]

    response = client.put(
        f"/api/citations/{citation}",
        json={"source_id": other, "person_id": person, "fact": "death", "page": "S. 3"},
    )
    assert response.status_code == 200
    assert response.json()["source_title"] == "Heimatschein"

    assert client.delete(f"/api/citations/{citation}").status_code == 204
    assert client.get(f"/api/persons/{person}/citations").json() == []


@pytest.mark.parametrize(
    "owner, fact",
    [("person", "marriage"), ("person", "end"), ("family", "birth"), ("family", "occupation")],
)
def test_fact_must_fit_owner(client, make_person, family, owner, fact):
    owner_field = {"person": ("person_id", make_person()), "family": ("family_id", family)}[owner]
    response = cite(client, source_id=make_source(client), fact=fact, **dict([owner_field]))
    assert response.status_code == 422


def test_citation_needs_exactly_one_owner(client, make_person, family):
    source = make_source(client)
    assert cite(client, source_id=source, fact="general").status_code == 422
    both = cite(client, source_id=source, person_id=make_person(), family_id=family, fact="general")
    assert both.status_code == 422


def test_citation_unknown_references(client, make_person):
    source = make_source(client)
    assert cite(client, source_id=999, person_id=make_person(), fact="name").status_code == 422
    assert cite(client, source_id=source, person_id=999, fact="name").status_code == 422
    assert cite(client, source_id=source, family_id=999, fact="general").status_code == 422


def test_citation_order_within_person(client, make_person):
    person = make_person()
    first, second = make_source(client, "Erste"), make_source(client, "Zweite")
    cite(client, source_id=second, person_id=person, fact="birth")
    cite(client, source_id=first, person_id=person, fact="birth")
    titles = [c["source_title"] for c in client.get(f"/api/persons/{person}/citations").json()]
    assert titles == ["Zweite", "Erste"]  # Reihenfolge des Anlegens


# --- Übersicht -------------------------------------------------------------------------


def test_citation_counts_in_tree(client, make_person, family):
    person = make_person()
    source = make_source(client)
    cite(client, source_id=source, person_id=person, fact="birth")
    cite(client, source_id=source, person_id=person, fact="birth")
    cite(client, source_id=source, person_id=person, fact="general")
    cite(client, source_id=source, family_id=family, fact="marriage")

    tree = client.get("/api/tree").json()
    by_id = {p["id"]: p for p in tree["persons"]}
    assert by_id[person]["citation_counts"] == {"birth": 2, "general": 1}
    assert tree["families"][0]["citation_counts"] == {"marriage": 1}
    assert client.get(f"/api/persons/{person}").json()["citation_counts"] == {
        "birth": 2,
        "general": 1,
    }


def test_source_uses(client, make_person, family):
    person = make_person("Anna", "Berger")
    source = make_source(client)
    cite(client, source_id=source, person_id=person, fact="birth", page="S. 1")
    cite(client, source_id=source, family_id=family, fact="marriage")

    assert client.get(f"/api/sources/{source}").json()["uses"] == 2
    uses = client.get(f"/api/sources/{source}/uses").json()
    assert [(u["person_id"], u["family_id"], u["fact"], u["owner_name"]) for u in uses] == [
        (person, None, "birth", "Anna Berger"),
        (None, family, "marriage", "Karl Person & Hedwig Person"),
    ]


# --- Löschen ---------------------------------------------------------------------------


def test_source_in_use_cannot_be_deleted(client, make_person):
    source = make_source(client)
    citation = cite(client, source_id=source, person_id=make_person(), fact="name").json()["id"]
    response = client.delete(f"/api/sources/{source}")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "source_in_use"

    client.delete(f"/api/citations/{citation}")
    assert client.delete(f"/api/sources/{source}").status_code == 204
    assert client.get(f"/api/sources/{source}").status_code == 404


def test_deleting_person_or_family_removes_citations(client, make_person, family):
    person = make_person()
    source = make_source(client)
    cite(client, source_id=source, person_id=person, fact="birth")
    cite(client, source_id=source, family_id=family, fact="marriage")

    assert client.delete(f"/api/persons/{person}").status_code == 204
    assert client.delete(f"/api/families/{family}").status_code == 204
    assert client.get(f"/api/sources/{source}").json()["uses"] == 0

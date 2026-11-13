"""Schnittstellen für mehrere Stammbäume (Plan 10, Schritt 4)."""

import pytest

from stammbaum.trees import read_last


def _ids_and_names(client):
    return [(t["name"], t["current"]) for t in client.get("/api/trees").json()]


def test_list_shows_start_tree_as_current(client):
    trees = client.get("/api/trees").json()
    assert len(trees) == 1
    assert trees[0]["name"] == "Mein Stammbaum"
    assert trees[0]["current"] is True
    assert trees[0]["id"].startswith("mein-stammbaum-")


def test_create_does_not_open(client):
    response = client.post("/api/trees", json={"name": "  Testfamilie "})
    assert response.status_code == 201
    created = response.json()
    assert created["name"] == "Testfamilie" and created["current"] is False
    assert _ids_and_names(client) == [("Mein Stammbaum", True), ("Testfamilie", False)]


@pytest.mark.parametrize(
    ("name", "code"),
    [("", "invalid_name"), ("   ", "invalid_name"), ("x" * 61, "invalid_name")],
)
def test_create_rejects_invalid_names(client, name, code):
    response = client.post("/api/trees", json={"name": name})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == code


def test_create_rejects_duplicate_name(client):
    response = client.post("/api/trees", json={"name": "mein stammbaum"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_taken"


def test_open_switches_data(client, make_person, settings):
    make_person("Erster")
    other = client.post("/api/trees", json={"name": "Zweiter"}).json()

    response = client.post(f"/api/trees/{other['id']}/open")
    assert response.status_code == 200
    assert response.json() == {**other, "current": True}
    assert client.get("/api/persons").json() == []  # neuer Baum ist leer
    assert read_last(settings) == other["id"]

    make_person("Zweite")
    start = next(t for t in client.get("/api/trees").json() if t["name"] == "Mein Stammbaum")
    client.post(f"/api/trees/{start['id']}/open")
    assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Erster"]


def test_rename_keeps_id(client):
    tree = client.get("/api/trees").json()[0]
    response = client.put(f"/api/trees/{tree['id']}", json={"name": "Meine Familie"})
    assert response.status_code == 200
    assert response.json() == {**tree, "name": "Meine Familie"}
    assert _ids_and_names(client) == [("Meine Familie", True)]


def test_rename_rejects_name_of_other_tree(client):
    client.post("/api/trees", json={"name": "Zweiter"})
    tree = client.get("/api/trees").json()[0]
    response = client.put(f"/api/trees/{tree['id']}", json={"name": "ZWEITER"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_taken"


def test_rename_open_tree_updates_window_title(tmp_path):
    from fastapi.testclient import TestClient

    from stammbaum.config import Settings
    from stammbaum.main import create_app

    titles = []
    app = create_app(Settings(data_dir=tmp_path), set_window_title=titles.append)
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            tree = client.get("/api/trees").json()[0]
            client.put(f"/api/trees/{tree['id']}", json={"name": "Meine Familie"})
            other = client.post("/api/trees", json={"name": "Anderer"}).json()
            client.put(f"/api/trees/{other['id']}", json={"name": "Noch anderer"})
            # nur der geöffnete Baum ändert den Fenstertitel
            assert titles == ["Mein Stammbaum – Stammbaum", "Meine Familie – Stammbaum"]
            assert app.state.trees.current.tree.name == "Meine Familie"
    finally:
        app.state.trees.close()


@pytest.mark.parametrize("tree_id", ["gibt-es-nicht-0000", "..", "%2e%2e", "..%2fbaeume", "C:"])
def test_unknown_or_invalid_ids_are_404(client, tree_id):
    assert client.post(f"/api/trees/{tree_id}/open").status_code == 404
    assert client.put(f"/api/trees/{tree_id}", json={"name": "x"}).status_code in (404, 405)


def test_open_broken_tree_keeps_current(client, settings):
    from stammbaum.config import TreePaths

    broken = client.post("/api/trees", json={"name": "Kaputt"}).json()
    from stammbaum.trees import get_tree

    TreePaths(get_tree(settings, broken["id"]).path).db_path.write_bytes(b"x" * 4096)
    response = client.post(f"/api/trees/{broken['id']}/open")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "tree_open_failed"
    assert [t["name"] for t in client.get("/api/trees").json() if t["current"]] == [
        "Mein Stammbaum"
    ]

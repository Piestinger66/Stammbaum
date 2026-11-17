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


def test_rename_moves_folder_and_keeps_suffix(client):
    tree = client.get("/api/trees").json()[0]
    response = client.put(f"/api/trees/{tree['id']}", json={"name": "Meine Familie"})
    assert response.status_code == 200
    suffix = tree["id"].rsplit("-", 1)[1]
    assert response.json() == {
        "id": f"meine-familie-{suffix}",
        "name": "Meine Familie",
        "current": True,
    }
    assert _ids_and_names(client) == [("Meine Familie", True)]
    assert client.get("/api/persons").status_code == 200  # Baum nach dem Umzug weiter offen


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
        with TestClient(
            app, base_url="http://127.0.0.1:8000", headers={"X-Stammbaum": "1"}
        ) as client:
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


# --- Aus Sicherung anlegen, Löschen (Schritt 5) ---------------------------------------------

PHOTO = "1-abcdef12.jpg"


@pytest.fixture
def karl_zip(client, make_person, tree_paths):
    """Sicherung des Start-Baums mit Person Karl und einem Foto – als Bytes."""
    make_person("Karl")
    tree_paths.photo_dir.mkdir(exist_ok=True)
    (tree_paths.photo_dir / PHOTO).write_bytes(b"foto")
    response = client.post("/api/backup")
    assert response.status_code == 200
    return response.content


def _tree_folders(settings):
    return sorted(p.name for p in settings.trees_dir.iterdir())


def _no_uploads_left(settings, tree_paths):
    for folder in (settings.data_dir, tree_paths.data_dir):
        assert not [p for p in folder.iterdir() if p.name.startswith(("upload-", "restore-"))]


def test_create_from_backup(client, karl_zip, settings, tree_paths):
    response = client.post("/api/trees/from-backup", params={"name": "Kopie"}, content=karl_zip)
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["name"] == "Kopie" and created["current"] is False

    from stammbaum.config import TreePaths
    from stammbaum.trees import get_tree

    paths = TreePaths(get_tree(settings, created["id"]).path)
    assert (paths.photo_dir / PHOTO).read_bytes() == b"foto"
    client.post(f"/api/trees/{created['id']}/open")
    assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Karl"]
    _no_uploads_left(settings, tree_paths)


def test_create_from_garbage_leaves_nothing(client, settings, tree_paths):
    before = _tree_folders(settings)
    response = client.post("/api/trees/from-backup", params={"name": "Kopie"}, content=b"kaputt")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_backup"
    assert _tree_folders(settings) == before
    _no_uploads_left(settings, tree_paths)


def test_create_from_backup_checks_name_first(client, karl_zip, settings):
    before = _tree_folders(settings)
    response = client.post(
        "/api/trees/from-backup", params={"name": "MEIN STAMMBAUM"}, content=karl_zip
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_taken"
    assert _tree_folders(settings) == before


@pytest.fixture
def trash(monkeypatch):
    """Statt Windows-Papierkorb: Ordner merken und entfernen (kein echter Papierkorb in Tests)."""
    import shutil

    calls = []

    def fake_send2trash(path):
        calls.append(path)
        shutil.rmtree(path)

    monkeypatch.setattr("stammbaum.workspace.send2trash", fake_send2trash)
    return calls


def _other_tree_with_data(client, make_person):
    """Zweiter Baum mit einer Person (hat damit eine Datenbank), danach zurück zum Start-Baum."""
    start = client.get("/api/trees").json()[0]
    other = client.post("/api/trees", json={"name": "Weg damit"}).json()
    client.post(f"/api/trees/{other['id']}/open")
    make_person("Sepp")
    client.post(f"/api/trees/{start['id']}/open")
    return other


def test_delete_backs_up_then_trashes(client, make_person, settings, trash):
    other = _other_tree_with_data(client, make_person)
    response = client.post(f"/api/trees/{other['id']}/delete", json={"name": " Weg damit "})
    assert response.status_code == 204, response.text

    assert [str(p) for p in trash] == [str(settings.trees_dir / other["id"])]
    assert [t["name"] for t in client.get("/api/trees").json()] == ["Mein Stammbaum"]
    [backup] = list(settings.deleted_dir.iterdir())
    assert backup.name.startswith(f"{other['id']}-") and backup.suffix == ".zip"
    # Die Sicherung lässt sich wieder als Baum anlegen.
    restored = client.post(
        "/api/trees/from-backup", params={"name": "Zurück"}, content=backup.read_bytes()
    )
    assert restored.status_code == 201
    client.post(f"/api/trees/{restored.json()['id']}/open")
    assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Sepp"]


def test_delete_never_opened_tree_needs_no_backup(client, settings, trash):
    other = client.post("/api/trees", json={"name": "Leer"}).json()
    assert client.post(f"/api/trees/{other['id']}/delete", json={"name": "Leer"}).status_code == 204
    assert not settings.deleted_dir.exists() or not any(settings.deleted_dir.iterdir())
    assert len(trash) == 1


def test_delete_open_tree_is_refused(client, trash):
    tree = client.get("/api/trees").json()[0]
    response = client.post(f"/api/trees/{tree['id']}/delete", json={"name": tree["name"]})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "tree_is_open"
    assert trash == []


def test_delete_with_wrong_name_is_refused(client, make_person, settings, trash):
    other = _other_tree_with_data(client, make_person)
    response = client.post(f"/api/trees/{other['id']}/delete", json={"name": "weg damit"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_mismatch"
    assert trash == [] and (settings.trees_dir / other["id"]).is_dir()
    assert not settings.deleted_dir.exists()


def test_delete_when_trash_fails_keeps_folder_and_backup(
    client, make_person, settings, monkeypatch
):
    def broken_trash(path):
        raise OSError("Papierkorb nicht verfügbar")

    monkeypatch.setattr("stammbaum.workspace.send2trash", broken_trash)
    other = _other_tree_with_data(client, make_person)
    response = client.post(f"/api/trees/{other['id']}/delete", json={"name": "Weg damit"})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "trash_failed"
    assert other["id"] in detail["message"]  # Ordner wird genannt
    assert (settings.trees_dir / other["id"]).is_dir()
    assert len(list(settings.deleted_dir.iterdir())) == 1


def test_delete_unknown_tree(client, trash):
    response = client.post("/api/trees/gibt-es-nicht-0000/delete", json={"name": "x"})
    assert response.status_code == 404


# --- Testfamilie laden (Plan 11, Schritt 3) -----------------------------------------------

TESTFAMILY_PERSONS = 31


def _load_testfamily(client):
    response = client.post("/api/trees/testfamily")
    assert response.status_code == 200, response.text
    return response.json()


def _person_names(client):
    return [p["given_names"] for p in client.get("/api/persons").json()]


def _testfamily_backups(settings, tree_id):
    from stammbaum.config import TreePaths
    from stammbaum.trees import get_tree

    folder = TreePaths(get_tree(settings, tree_id).path).backup_dir
    return [p.name for p in folder.glob("*-vor-testfamilie.zip")] if folder.is_dir() else []


def test_load_testfamily_creates_and_opens(client, settings):
    tree = _load_testfamily(client)
    assert tree["name"] == "Testfamilie" and tree["current"] is True
    assert len(_person_names(client)) == TESTFAMILY_PERSONS
    karl = next(p for p in client.get("/api/persons").json() if p["given_names"] == "Karl")
    assert karl["photo_url"]
    assert client.get(karl["photo_url"]).status_code == 200
    # Arbeitsordner aufgeräumt
    assert not [p for p in settings.data_dir.iterdir() if p.name.startswith("testfamilie-")]


def test_load_testfamily_replaces_closed_tree(client, make_person, settings):
    start = client.get("/api/trees").json()[0]
    family = _load_testfamily(client)
    make_person("Experiment")
    client.post(f"/api/trees/{start['id']}/open")

    again = _load_testfamily(client)
    assert again["id"] == family["id"]  # derselbe Baum, nicht ein zweiter
    assert "Experiment" not in _person_names(client)
    assert len(_person_names(client)) == TESTFAMILY_PERSONS
    assert len(_testfamily_backups(settings, family["id"])) == 1
    assert [t["name"] for t in client.get("/api/trees").json()] == ["Mein Stammbaum", "Testfamilie"]


def test_load_testfamily_replaces_open_tree(client, make_person, settings):
    family = _load_testfamily(client)
    make_person("Experiment")
    _load_testfamily(client)
    assert "Experiment" not in _person_names(client)
    assert len(_person_names(client)) == TESTFAMILY_PERSONS
    assert len(_testfamily_backups(settings, family["id"])) == 1


def test_load_testfamily_leaves_other_trees_alone(client, make_person):
    start = client.get("/api/trees").json()[0]
    make_person("Echt")
    _load_testfamily(client)
    _load_testfamily(client)
    client.post(f"/api/trees/{start['id']}/open")
    assert _person_names(client) == ["Echt"]


def test_failed_build_changes_nothing(client, make_person, settings, monkeypatch):
    family = _load_testfamily(client)
    make_person("Experiment")

    def broken(*args, **kwargs):
        raise ValueError("kaputte Testdatei")

    monkeypatch.setattr("stammbaum.services.testfamily.load_seed", broken)
    response = client.post("/api/trees/testfamily")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "testfamily_failed"
    assert "Experiment" in _person_names(client)  # Testfamilie unverändert
    assert _testfamily_backups(settings, family["id"]) == []  # nichts begonnen
    assert not [p for p in settings.data_dir.iterdir() if p.name.startswith("testfamilie-")]


def test_load_testfamily_into_never_opened_tree(client):
    """Baum „Testfamilie“ angelegt, aber nie geöffnet (keine Datenbank): wird befüllt."""
    empty = client.post("/api/trees", json={"name": "Testfamilie"}).json()
    tree = _load_testfamily(client)
    assert tree["id"] == empty["id"]
    assert len(_person_names(client)) == TESTFAMILY_PERSONS

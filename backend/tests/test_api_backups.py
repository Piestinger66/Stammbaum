"""Endpunkte zum Auflisten, Wiederherstellen und Löschen von Sicherungen (Plan 8)."""

from stammbaum.api import backups as backups_api


def names(client):
    return [p["given_names"] for p in client.get("/api/persons").json()]


def make_backup(client):
    client.post("/api/backup")
    return client.get("/api/backups").json()[0]["name"]


def test_list_empty(client):
    assert client.get("/api/backups").json() == []


def test_list_shows_details(client, make_person):
    make_person("Karl")
    client.post("/api/backup")
    [entry] = client.get("/api/backups").json()
    assert entry["name"].startswith("stammbaum-") and entry["name"].endswith(".zip")
    assert entry["reason"] is None
    assert entry["persons"] == 1
    assert entry["size"] > 0
    assert "created" in entry


def test_restore_by_name(client, make_person):
    make_person("Karl")
    name = make_backup(client)
    make_person("Hedwig")

    response = client.post(f"/api/backups/{name}/restore")

    assert response.status_code == 200
    assert response.json()["safety_backup"].endswith("-vor-wiederherstellen.zip")
    assert names(client) == ["Karl"]


def test_restore_invalid_or_missing_name(client):
    assert client.post("/api/backups/boese.zip/restore").status_code == 422
    assert client.post("/api/backups/..%2Fstammbaum.db/restore").status_code in (404, 422)
    missing = client.post("/api/backups/stammbaum-20200101-000000.zip/restore")
    assert missing.status_code == 404


def test_restore_upload(client, make_person, tree_paths):
    make_person("Karl")
    name = make_backup(client)
    data = (tree_paths.backup_dir / name).read_bytes()
    make_person("Hedwig")

    response = client.post("/api/backups/restore", content=data)

    assert response.status_code == 200
    assert names(client) == ["Karl"]
    assert not any(p.name.startswith("upload-") for p in tree_paths.data_dir.iterdir())


def test_restore_upload_garbage(client, make_person, tree_paths):
    make_person("Karl")
    response = client.post("/api/backups/restore", content=b"kein zip")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_backup"
    assert names(client) == ["Karl"]
    assert not any(p.name.startswith("upload-") for p in tree_paths.data_dir.iterdir())


def test_restore_upload_too_large(client, tree_paths, monkeypatch):
    monkeypatch.setattr(backups_api, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/api/backups/restore", content=b"x" * 100)
    assert response.status_code == 413
    assert not any(p.name.startswith("upload-") for p in tree_paths.data_dir.iterdir())


def test_delete_backup(client, tree_paths):
    name = make_backup(client)
    assert client.delete(f"/api/backups/{name}").status_code == 204
    assert not (tree_paths.backup_dir / name).exists()
    assert client.get("/api/backups").json() == []


def test_delete_invalid_or_missing_name(client):
    assert client.delete("/api/backups/notizen.txt").status_code == 422
    assert client.delete("/api/backups/stammbaum-20200101-000000.zip").status_code == 404


def test_foreign_origin_is_blocked(client):
    name = make_backup(client)
    headers = {"Origin": "https://boese-seite.example"}
    assert client.post(f"/api/backups/{name}/restore", headers=headers).status_code == 403
    assert client.delete(f"/api/backups/{name}", headers=headers).status_code == 403

"""Datei öffnen über einen nativen Dialog (Wunschliste 7, nur im pywebview-Fenster)."""

import pytest
from fastapi.testclient import TestClient

from stammbaum.main import create_app

ZIP_BYTES = b"PK\x03\x04" + b"inhalt" * 10


class FakeOpenDialog:
    """Ersetzt den nativen „Öffnen“-Dialog: merkt sich den Startordner, liefert einen Pfad."""

    def __init__(self, chosen):
        self.chosen = chosen
        self.started_in: list = []

    def __call__(self, start_dir):
        self.started_in.append(start_dir)
        return self.chosen


@pytest.fixture
def make_client(settings):
    apps = []

    def make(chosen):
        dialog = FakeOpenDialog(chosen)
        app = create_app(settings, open_dialog=dialog)
        apps.append(app)
        client = TestClient(app, base_url="http://127.0.0.1:8000")
        client.dialog = dialog
        return client

    yield make
    for app in apps:
        app.state.trees.close()


def test_capabilities_report_open_dialog(make_client, client):
    assert client.get("/api/capabilities").json()["native_open_dialog"] is False
    assert make_client(None).get("/api/capabilities").json()["native_open_dialog"] is True


def test_pick_zip_only_in_window(client):
    response = client.post("/api/files/pick-zip?start=backups")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "no_open_dialog"


def test_pick_zip_returns_chosen_file(make_client, tmp_path):
    chosen = tmp_path / "sicherung.zip"
    chosen.write_bytes(ZIP_BYTES)
    client = make_client(chosen)
    response = client.post("/api/files/pick-zip?start=backups")
    assert response.status_code == 200
    assert response.content == ZIP_BYTES
    assert 'filename="sicherung.zip"' in response.headers["content-disposition"]


def test_pick_zip_starts_in_backups_of_open_tree(make_client, settings):
    client = make_client(None)
    client.post("/api/files/pick-zip?start=backups")
    ws = client.app.state.trees.current
    assert client.dialog.started_in == [ws.paths.backup_dir]
    assert ws.paths.backup_dir.is_dir()  # angelegt, damit der Dialog dort starten kann


def test_pick_zip_starts_in_deleted_trees_or_trees(make_client, settings):
    client = make_client(None)
    client.post("/api/files/pick-zip?start=deleted")
    settings.deleted_dir.mkdir()
    client.post("/api/files/pick-zip?start=deleted")
    assert client.dialog.started_in == [settings.trees_dir, settings.deleted_dir]


def test_pick_zip_cancelled(make_client):
    response = make_client(None).post("/api/files/pick-zip?start=backups")
    assert response.status_code == 204


def test_pick_zip_rejects_other_files(make_client, tmp_path):
    chosen = tmp_path / "bild.png"
    chosen.write_bytes(b"\x89PNG\r\n\x1a\n")
    response = make_client(chosen).post("/api/files/pick-zip?start=backups")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "not_a_zip"


def test_pick_zip_rejects_unknown_start(make_client):
    response = make_client(None).post("/api/files/pick-zip?start=..")
    assert response.status_code == 422

"""Speichern über einen nativen Dialog (nur im pywebview-Fenster vorhanden)."""

import zipfile

import pytest
from fastapi.testclient import TestClient

from stammbaum.main import create_app


class FakeDialog:
    """Ersetzt den nativen „Speichern unter“-Dialog: liefert einen festen Pfad oder None."""

    def __init__(self, target):
        self.target = target
        self.suggested: list[str] = []

    def __call__(self, suggested_name: str):
        self.suggested.append(suggested_name)
        return self.target


@pytest.fixture
def window_client(settings, tmp_path):
    """Client wie im Fenster: mit (gefälschtem) Speichern-Dialog."""
    dialog = FakeDialog(tmp_path / "ziel" / "datei")
    (tmp_path / "ziel").mkdir()
    app = create_app(settings, save_dialog=dialog)
    with TestClient(app, base_url="http://127.0.0.1:8000") as test_client:
        test_client.dialog = dialog
        yield test_client
    app.state.engine.dispose()


def test_capabilities_in_browser_without_dialog(client):
    assert client.get("/api/capabilities").json() == {"native_save_dialog": False}


def test_capabilities_in_window_with_dialog(window_client):
    assert window_client.get("/api/capabilities").json() == {"native_save_dialog": True}


def test_save_without_dialog_is_not_found(client):
    assert client.post("/api/files/save", json={"kind": "gedcom"}).status_code == 404


def test_save_gedcom_writes_to_chosen_path(window_client, make_person):
    window_client.post("/api/persons", json={"given_names": "Karl", "surname": "Berger"})
    response = window_client.post("/api/files/save", json={"kind": "gedcom"})
    assert response.status_code == 200
    target = window_client.dialog.target
    assert response.json() == {"saved": target.name}
    assert window_client.dialog.suggested == ["stammbaum.ged"]
    content = target.read_text(encoding="utf-8")
    assert content.startswith("0 HEAD") and "Karl" in content


def test_save_backup_writes_zip_to_chosen_path(window_client, settings):
    response = window_client.post("/api/files/save", json={"kind": "backup"})
    assert response.json() == {"saved": window_client.dialog.target.name}
    assert window_client.dialog.suggested[0].startswith("stammbaum-")
    with zipfile.ZipFile(window_client.dialog.target) as archive:
        assert "stammbaum.db" in archive.namelist()
    # Wie im Browser bleibt die Sicherung zusätzlich in data/backups.
    assert any(settings.backup_dir.glob("stammbaum-*.zip"))


def test_save_cancelled_writes_nothing(window_client, tmp_path):
    window_client.dialog.target = None
    response = window_client.post("/api/files/save", json={"kind": "gedcom"})
    assert response.json() == {"saved": None}
    assert list((tmp_path / "ziel").iterdir()) == []


def test_save_rejects_unknown_kind_and_ignores_path_in_request(window_client, tmp_path):
    assert window_client.post("/api/files/save", json={"kind": "datenbank"}).status_code == 422
    # Ein mitgeschickter Pfad darf keine Wirkung haben – der Pfad kommt nur aus dem Dialog.
    evil = tmp_path / "boese.txt"
    response = window_client.post("/api/files/save", json={"kind": "gedcom", "path": str(evil)})
    assert response.status_code == 422
    assert not evil.exists()


def test_save_rejects_foreign_origin(window_client):
    response = window_client.post(
        "/api/files/save", json={"kind": "gedcom"}, headers={"Origin": "https://example.com"}
    )
    assert response.status_code == 403
    assert window_client.dialog.suggested == []

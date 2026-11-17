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
    with TestClient(
        app, base_url="http://127.0.0.1:8000", headers={"X-Stammbaum": "1"}
    ) as test_client:
        test_client.dialog = dialog
        yield test_client
    app.state.trees.close()


def test_capabilities_in_browser_without_dialog(client):
    assert client.get("/api/capabilities").json()["native_save_dialog"] is False


def test_capabilities_in_window_with_dialog(window_client):
    assert window_client.get("/api/capabilities").json()["native_save_dialog"] is True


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
    # Standard: Lebende anonymisiert (Karl hat keine Daten → gilt als lebend).
    assert content.startswith("0 HEAD") and "Lebend /Berger/" in content
    assert "Karl" not in content


def test_save_gedcom_complete_on_request(window_client):
    window_client.post("/api/persons", json={"given_names": "Karl", "surname": "Berger"})
    response = window_client.post(
        "/api/files/save", json={"kind": "gedcom", "anonymize_living": False}
    )
    assert response.status_code == 200
    assert "1 NAME Karl /Berger/" in window_client.dialog.target.read_text(encoding="utf-8")


def test_save_backup_writes_zip_to_chosen_path(window_client, tree_paths):
    response = window_client.post("/api/files/save", json={"kind": "backup"})
    assert response.json() == {"saved": window_client.dialog.target.name}
    assert window_client.dialog.suggested[0].startswith("stammbaum-")
    with zipfile.ZipFile(window_client.dialog.target) as archive:
        assert "stammbaum.db" in archive.namelist()
    # Wie im Browser bleibt die Sicherung zusätzlich in data/backups.
    assert any(tree_paths.backup_dir.glob("stammbaum-*.zip"))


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


# --- Bild der Ansicht (Plan 6, Schritt 6): Inhalt kommt vom Frontend, Pfad nur aus dem Dialog ---

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
PDF = b"%PDF-1.3\n" + b"\x00" * 20
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'


def save_image(client, body, fmt="png", name="Ganzer Baum"):
    return client.post(f"/api/files/save-image?format={fmt}&name={name}", content=body)


def test_save_image_without_dialog_is_not_found(client):
    assert save_image(client, PNG).status_code == 404


@pytest.mark.parametrize(("fmt", "body"), [("png", PNG), ("pdf", PDF), ("svg", SVG)])
def test_save_image_writes_bytes_to_chosen_path(window_client, tmp_path, fmt, body):
    response = save_image(window_client, body, fmt=fmt)
    assert response.json() == {"saved": "datei"}
    assert (tmp_path / "ziel" / "datei").read_bytes() == body
    assert window_client.dialog.suggested == [f"Ganzer Baum.{fmt}"]


def test_save_image_suggests_safe_name(window_client):
    save_image(window_client, PNG, name="../böse:name")
    save_image(window_client, PNG, name="")
    assert window_client.dialog.suggested == ["böse name.png", "stammbaum.png"]


def test_save_image_rejects_content_not_matching_format(window_client, tmp_path):
    assert save_image(window_client, PDF, fmt="png").status_code == 422
    assert save_image(window_client, PNG, fmt="exe").status_code == 422
    assert window_client.dialog.suggested == []


def test_save_image_rejects_too_large_body(window_client, monkeypatch):
    monkeypatch.setattr("stammbaum.api.files.MAX_IMAGE_BYTES", 10)
    assert save_image(window_client, PNG).status_code == 413
    assert window_client.dialog.suggested == []


def test_save_image_cancelled_writes_nothing(window_client, tmp_path):
    window_client.dialog.target = None
    assert save_image(window_client, PNG).json() == {"saved": None}
    assert list((tmp_path / "ziel").iterdir()) == []


def test_save_image_rejects_foreign_origin(window_client):
    response = window_client.post(
        "/api/files/save-image?format=png",
        content=PNG,
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert window_client.dialog.suggested == []

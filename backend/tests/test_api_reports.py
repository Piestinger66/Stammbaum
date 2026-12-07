"""API der PDF-Berichte (Plan 22, Tranche D)."""

import io

import pytest
from apiclient import anonymous_client, api_client
from pypdf import PdfReader

from stammbaum.main import create_app
from stammbaum.security import APP_HEADER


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
    dialog = FakeDialog(tmp_path / "bericht.pdf")
    app = create_app(settings, save_dialog=dialog)
    with api_client(app) as test_client:
        test_client.dialog = dialog
        yield test_client
    app.state.trees.close()


def pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)


@pytest.fixture
def karl(make_person):
    return make_person("Jürgen", "Müller", deceased=True)


def test_person_sheet_download(client, karl):
    response = client.get("/api/reports/person", params={"person_id": karl})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert response.headers["x-stammbaum-seiten"] == "1"
    disposition = response.headers["content-disposition"]
    assert disposition.startswith("attachment;")
    assert 'filename="Personenblatt Jurgen Muller.pdf"' in disposition
    assert "filename*=utf-8''Personenblatt%20J%C3%BCrgen%20M%C3%BCller.pdf" in disposition
    assert "Personenblatt: Jürgen Müller" in pdf_text(response.content)


@pytest.mark.parametrize("kind", ["ancestors", "descendants"])
def test_lists_download(client, karl, kind):
    response = client.get(f"/api/reports/{kind}", params={"person_id": karl, "generations": 3})
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


def test_unknown_kind(client, karl):
    assert client.get("/api/reports/family", params={"person_id": karl}).status_code == 422


@pytest.mark.parametrize("generations", [0, 100, "abc"])
def test_generations_out_of_range(client, karl, generations):
    params = {"person_id": karl, "generations": generations}
    assert client.get("/api/reports/ancestors", params=params).status_code == 422


def test_unknown_query_field_is_refused(client, karl):
    params = {"person_id": karl, "path": "C:/Windows/x.pdf"}
    assert client.get("/api/reports/person", params=params).status_code == 422


def test_unknown_person(client):
    response = client.get("/api/reports/person", params={"person_id": 999})
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "person_not_found"


def test_living_person_anonymized_on_request(client, make_person):
    lena = make_person("Lena", "Gruber")  # ohne Daten → gilt als lebend
    params = {"person_id": lena, "anonymize_living": True}
    text = pdf_text(client.get("/api/reports/person", params=params).content)
    assert "Lena" not in text and "Gruber" not in text
    assert "Lebende Person" in text
    complete = pdf_text(client.get("/api/reports/person", params={"person_id": lena}).content)
    assert "Lena Gruber" in complete  # Standard: Häkchen aus


def test_summary(client, karl, make_person):
    lena = make_person("Lena", "Gruber")
    assert client.get("/api/reports/summary", params={"person_id": karl}).json() == {
        "living_main": False
    }
    assert client.get("/api/reports/summary", params={"person_id": lena}).json() == {
        "living_main": True
    }
    response = client.get("/api/reports/summary", params={"person_id": 999})
    assert response.status_code == 404


def test_reports_need_session(client, karl):
    stranger = anonymous_client(client.app)
    response = stranger.get("/api/reports/person", params={"person_id": karl})
    assert response.status_code == 401


def test_save_needs_app_header(window_client, make_person):
    window_client.headers.pop(APP_HEADER)
    response = window_client.post("/api/reports/person/save", json={"person_id": 1})
    assert response.status_code == 403


# --- Speichern über den nativen Dialog ------------------------------------------------------


def test_save_writes_chosen_file(window_client):
    karl = window_client.post(
        "/api/persons", json={"given_names": "Karl", "surname": "Berger", "deceased": True}
    ).json()["id"]
    response = window_client.post(
        "/api/reports/ancestors/save", json={"person_id": karl, "generations": 5}
    )
    assert response.status_code == 200
    target = window_client.dialog.target
    assert response.json() == {"saved": target.name, "pages": 1}
    assert window_client.dialog.suggested == ["Ahnenliste Karl Berger.pdf"]
    assert target.read_bytes().startswith(b"%PDF-")


def test_save_cancelled(window_client):
    karl = window_client.post("/api/persons", json={"given_names": "Karl"}).json()["id"]
    window_client.dialog.target = None
    response = window_client.post("/api/reports/person/save", json={"person_id": karl})
    assert response.json() == {"saved": None, "pages": 0}


def test_save_without_dialog(client, karl):
    response = client.post("/api/reports/person/save", json={"person_id": karl})
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "no_save_dialog"


def test_save_refuses_path(window_client):
    karl = window_client.post("/api/persons", json={"given_names": "Karl"}).json()["id"]
    response = window_client.post(
        "/api/reports/person/save", json={"person_id": karl, "path": "C:/Windows/x.pdf"}
    )
    assert response.status_code == 422
    assert window_client.dialog.suggested == []


def test_save_unknown_person(window_client):
    response = window_client.post("/api/reports/person/save", json={"person_id": 999})
    assert response.status_code == 404
    assert window_client.dialog.suggested == []  # kein Dialog für einen Fehler

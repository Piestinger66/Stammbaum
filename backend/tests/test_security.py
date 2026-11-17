"""Schutz der lokalen API gegen Zugriffe fremder Webseiten (DNS-Rebinding, CSRF)."""

import pytest

from stammbaum.security import APP_HEADER


def test_foreign_host_is_rejected(client):
    # DNS-Rebinding: Browser schickt die Anfrage mit dem Hostnamen der fremden Seite.
    response = client.get("/api/tree", headers={"Host": "boese-seite.example:8000"})
    assert response.status_code == 400


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8000", "localhost"])
def test_local_hosts_are_accepted(client, host):
    assert client.get("/api/health", headers={"Host": host}).status_code == 200


def test_foreign_origin_cannot_change_data(client):
    response = client.post(
        "/api/persons",
        json={"given_names": "Eindringling"},
        headers={"Origin": "https://boese-seite.example"},
    )
    assert response.status_code == 403
    assert client.get("/api/persons").json() == []


def test_null_origin_cannot_change_data(client):
    # "null" schicken z. B. Sandbox-iframes und lokale Dateien.
    response = client.post("/api/backup", headers={"Origin": "null"})
    assert response.status_code == 403


@pytest.mark.parametrize("origin", ["http://127.0.0.1:8000", "http://localhost:5173"])
def test_local_origin_can_change_data(client, origin):
    response = client.post("/api/persons", json={"given_names": "A"}, headers={"Origin": origin})
    assert response.status_code == 201


def test_request_without_origin_is_allowed(client):
    # Werkzeuge wie curl oder die Tests selbst schicken keinen Origin-Header.
    assert client.post("/api/persons", json={"given_names": "A"}).status_code == 201


# --- F2: Pflicht-Header für ändernde Anfragen -----------------------------------------
# Eine Seite auf einer anderen localhost-Adresse (Dev-Server, Jupyter …) besteht die
# Origin-Prüfung. Einen eigenen Header kann sie aber nur nach einem CORS-Preflight setzen,
# den dieser Server nie erlaubt. Einfache POSTs (Formular, fetch mode "no-cors") fallen raus.


@pytest.mark.parametrize("origin", [None, "http://localhost:3000"])
def test_change_without_app_header_is_refused(client, origin):
    client.headers.pop(APP_HEADER)
    headers = {} if origin is None else {"Origin": origin}
    response = client.post("/api/persons", json={"given_names": "A"}, headers=headers)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "missing_app_header"
    assert client.get("/api/persons").json() == []


def test_wrong_app_header_value_is_refused(client):
    response = client.post("/api/backup", headers={APP_HEADER: "0"})
    assert response.status_code == 403


def test_reading_needs_no_app_header(client):
    client.headers.pop(APP_HEADER)
    assert client.get("/api/persons").status_code == 200

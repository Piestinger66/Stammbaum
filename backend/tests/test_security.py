"""Schutz der lokalen API gegen Zugriffe fremder Webseiten (DNS-Rebinding, CSRF)."""

import pytest
from apiclient import anonymous_client

from stammbaum.security import APP_HEADER, SESSION_COOKIE, session_url, write_session_url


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


# --- F1/F7: Sitzungsgeheimnis (Plan 15) -----------------------------------------------
# Ein fremder lokaler Prozess (auch unter anderem Windows-Konto) kennt Adresse und Header,
# aber nicht das Geheimnis – das hat nur das Programmfenster bzw. wer den Datenordner lesen kann.


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_api_without_session_is_refused(client, method):
    response = anonymous_client(client.app).request(method, "/api/persons", json={})
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "no_session"


def test_wrong_session_cookie_is_refused(client):
    stranger = anonymous_client(client.app)
    stranger.cookies.set(SESSION_COOKIE, "geraten")
    assert stranger.get("/api/persons").status_code == 401


def test_health_needs_no_session(client):
    assert anonymous_client(client.app).get("/api/health").status_code == 200


def test_session_with_wrong_token_sets_no_cookie(client):
    stranger = anonymous_client(client.app)
    response = stranger.get("/api/session?token=geraten", follow_redirects=False)
    assert response.status_code == 401
    assert "set-cookie" not in response.headers
    assert stranger.get("/api/persons").status_code == 401


def test_session_sets_strict_cookie_and_redirects(client):
    window = anonymous_client(client.app)
    token = client.app.state.session_token
    response = window.get(f"/api/session?token={token}", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
    assert "expires" not in cookie and "max-age" not in cookie  # nur für diese Sitzung
    assert window.get("/api/persons").status_code == 200


def test_cookie_holds_a_session_id_not_the_secret(client):
    # Cookies auf localhost sind nicht port-isoliert: Ein anderer lokaler Server bekäme das
    # Cookie mitgeschickt. Darin darf deshalb nicht das Anmelde-Geheimnis selbst stehen.
    window = anonymous_client(client.app)
    token = client.app.state.session_token
    window.get(f"/api/session?token={token}", follow_redirects=False)
    session_id = window.cookies.get(SESSION_COOKIE)
    assert session_id and session_id != token and len(session_id) >= 40


def test_secret_as_cookie_is_refused(client):
    stranger = anonymous_client(client.app)
    stranger.cookies.set(SESSION_COOKIE, client.app.state.session_token)
    assert stranger.get("/api/persons").status_code == 401


def test_every_login_gets_its_own_session_id(client):
    token = client.app.state.session_token
    first, second = anonymous_client(client.app), anonymous_client(client.app)
    first.get(f"/api/session?token={token}", follow_redirects=False)
    second.get(f"/api/session?token={token}", follow_redirects=False)
    assert first.cookies.get(SESSION_COOKIE) != second.cookies.get(SESSION_COOKIE)
    assert first.get("/api/persons").status_code == 200
    assert second.get("/api/persons").status_code == 200


def test_session_ids_do_not_carry_over_to_another_app(client, settings):
    from stammbaum.main import create_app

    session_id = client.cookies.get(SESSION_COOKIE)
    other = create_app(settings)
    try:
        stranger = anonymous_client(other)
        stranger.cookies.set(SESSION_COOKIE, session_id)
        assert stranger.get("/api/persons").status_code == 401
    finally:
        other.state.trees.close()


def test_every_app_gets_its_own_secret(settings):
    from stammbaum.main import create_app

    first, second = create_app(settings), create_app(settings)
    try:
        assert len(first.state.session_token) >= 40
        assert first.state.session_token != second.state.session_token
    finally:
        first.state.trees.close()
        second.state.trees.close()


def test_session_url_is_written_to_the_data_dir(tmp_path):
    path = write_session_url(tmp_path, 8123, "abc_DEF-1")
    assert path == tmp_path / "sitzung.url"
    assert path.read_text(encoding="utf-8") == (
        "http://127.0.0.1:8123/api/session?token=abc_DEF-1\n"
    )


def test_start_code_can_choose_the_secret(settings):
    # Das Fenster wird VOR der App angelegt (Dialoge brauchen es) und braucht die Adresse samt
    # Geheimnis schon dann – window.py erzeugt es deshalb selbst und reicht es durch.
    from stammbaum.main import create_app

    app = create_app(settings, session_token="vom-fenster")
    try:
        assert app.state.session_token == "vom-fenster"
    finally:
        app.state.trees.close()


def test_session_url():
    assert session_url(4711, "t0k") == "http://127.0.0.1:4711/api/session?token=t0k"

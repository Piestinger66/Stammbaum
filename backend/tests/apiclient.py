"""Test-Client wie die Oberfläche: lokale Adresse, Pflicht-Header (F2), Sitzungs-Cookie (F1)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from stammbaum.security import APP_HEADER, SESSION_COOKIE

BASE_URL = "http://127.0.0.1:8000"  # Der Server akzeptiert nur lokale Host-Angaben.


def anonymous_client(app: FastAPI) -> TestClient:
    """Wie ein fremder lokaler Prozess: kennt den Header, aber nicht das Sitzungsgeheimnis."""
    return TestClient(app, base_url=BASE_URL, headers={APP_HEADER: "1"})


def api_client(app: FastAPI) -> TestClient:
    """Angemeldeter Client – wie das Programmfenster nach /api/session."""
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    return client

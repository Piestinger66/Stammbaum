"""Zu große Zahlen (Sicherheitsprüfung Plan 20, Nebenbefund).

SQLite speichert höchstens 64-Bit-Ganzzahlen. Eine größere Id in Pfad oder Daten ließ den
Datenbanktreiber mit OverflowError abbrechen – der Server antwortete mit 500. Jetzt gibt es eine
klare fachliche Meldung, und es wird nichts gespeichert.
"""

import pytest

BIG = 2**70

CASES = [
    ("GET", f"/api/persons/{BIG}", None),
    ("GET", f"/api/places/{BIG}", None),
    ("GET", f"/api/sources/{BIG}", None),
    ("GET", f"/api/research/{BIG}", None),
    ("GET", f"/api/persons/{BIG}/research", None),
    ("POST", "/api/research", {"title": "x", "person_id": BIG}),
    ("POST", "/api/families", {"partner1_id": BIG}),
]


@pytest.mark.parametrize(("method", "path", "body"), CASES)
def test_too_large_number_is_clean_error(client, method, path, body):
    response = client.request(method, path, json=body)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "number_too_large"


def test_too_large_number_saves_nothing(client):
    client.post("/api/research", json={"title": "x", "person_id": BIG})
    client.post("/api/families", json={"partner1_id": BIG})
    assert client.get("/api/research").json() == []
    assert client.get("/api/tree").json()["families"] == []

import sqlite3
import zipfile

URL = "/api/settings/appearance"


def test_appearance_defaults_to_classic_without_overrides(client):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == {"style": "classic", "colors": {}}


def test_appearance_roundtrip(client):
    body = {"style": "branches", "colors": {"branches": {"edge": "#5a3e2b"}}}
    assert client.put(URL, json=body).json() == body
    assert client.get(URL).json() == body


def test_appearance_put_replaces_previous_value(client):
    client.put(URL, json={"style": "branches", "colors": {"classic": {"text": "#000000"}}})
    client.put(URL, json={"style": "classic", "colors": {}})
    assert client.get(URL).json() == {"style": "classic", "colors": {}}


def test_appearance_normalizes_color_to_lowercase(client):
    body = {"style": "classic", "colors": {"classic": {"cardMale": "#AABBCC"}}}
    assert client.put(URL, json=body).json()["colors"]["classic"]["cardMale"] == "#aabbcc"


def test_appearance_drops_empty_style_entries(client):
    body = {"style": "classic", "colors": {"branches": {}}}
    assert client.put(URL, json=body).json() == {"style": "classic", "colors": {}}


def test_appearance_rejects_invalid_values(client):
    invalid = [
        {"style": "verspielt", "colors": {}},
        {"style": "classic", "colors": {"verspielt": {"edge": "#000000"}}},
        {"style": "classic", "colors": {"classic": {"rahmen": "#000000"}}},
        {"style": "classic", "colors": {"classic": {"edge": "red"}}},
        {"style": "classic", "colors": {"classic": {"edge": "#12345"}}},
        {"style": "classic", "colors": {"classic": {"edge": "#1234567"}}},
    ]
    for body in invalid:
        assert client.put(URL, json=body).status_code == 422, body


def test_backup_contains_appearance(client, tmp_path):
    client.put(URL, json={"style": "branches", "colors": {}})
    response = client.post("/api/backup")
    zip_path = tmp_path / "sicherung.zip"
    zip_path.write_bytes(response.content)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract("stammbaum.db", tmp_path / "entpackt")
    connection = sqlite3.connect(tmp_path / "entpackt" / "stammbaum.db")
    try:
        (value,) = connection.execute(
            "SELECT value FROM setting WHERE key = 'appearance'"
        ).fetchone()
    finally:
        connection.close()
    assert '"branches"' in value

import sqlite3
import zipfile

URL = "/api/settings/appearance"


def test_appearance_defaults_to_classic_without_overrides(client):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == {"colors": {}, "show_research": True}


def test_appearance_roundtrip(client):
    body = {"colors": {"branches": {"edge": "#5a3e2b"}}, "show_research": False}
    assert client.put(URL, json=body).json() == body
    assert client.get(URL).json() == body


def test_appearance_put_replaces_previous_value(client):
    client.put(URL, json={"colors": {"classic": {"text": "#000000"}}})
    client.put(URL, json={"colors": {}})
    assert client.get(URL).json() == {"colors": {}, "show_research": True}


def test_appearance_normalizes_color_to_lowercase(client):
    body = {"colors": {"classic": {"cardMale": "#AABBCC"}}}
    assert client.put(URL, json=body).json()["colors"]["classic"]["cardMale"] == "#aabbcc"


def test_appearance_drops_empty_style_entries(client):
    body = {"colors": {"branches": {}}}
    assert client.put(URL, json=body).json() == {"colors": {}, "show_research": True}


def test_appearance_rejects_invalid_values(client):
    invalid = [
        {"colors": {"verspielt": {"edge": "#000000"}}},
        {"colors": {"classic": {"rahmen": "#000000"}}},
        {"colors": {"classic": {"edge": "red"}}},
        {"colors": {"classic": {"edge": "#12345"}}},
        {"colors": {"classic": {"edge": "#1234567"}}},
    ]
    for body in invalid:
        assert client.put(URL, json=body).status_code == 422, body


def test_backup_contains_appearance(client, tmp_path):
    client.put(URL, json={"colors": {"branches": {"edge": "#000000"}}})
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


def test_appearance_ignores_old_style_field(client):
    # Bis Plan 4 stand die Darstellung hier; seit Plan 5 gehört sie zur Ansicht.
    response = client.put(URL, json={"style": "branches", "colors": {}})
    assert response.status_code == 200
    assert response.json() == {"colors": {}, "show_research": True}


def test_show_research_defaults_to_on_for_old_values(client, tree_paths):
    """Plan 20: gespeicherte Darstellung ohne das Feld (vor Plan 20) → Kartenzeichen an."""
    client.put(URL, json={"colors": {"classic": {"text": "#000000"}}})
    con = sqlite3.connect(tree_paths.db_path)
    con.execute(
        "UPDATE setting SET value = ? WHERE key = 'appearance'",
        ('{"colors": {"classic": {"text": "#000000"}}}',),
    )
    con.commit()
    con.close()
    assert client.get(URL).json()["show_research"] is True


def test_show_research_must_be_boolean(client):
    assert client.put(URL, json={"colors": {}, "show_research": "vielleicht"}).status_code == 422

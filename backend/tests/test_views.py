import sqlite3
import zipfile

URL = "/api/views"
EMPTY_COLLAPSE = {"up": [], "down": [], "order": []}


def default_view_id(client) -> int:
    return client.get(URL).json()[0]["id"]


def test_list_creates_default_view(client):
    response = client.get(URL)
    assert response.status_code == 200
    views = response.json()
    assert len(views) == 1
    assert views[0]["name"] == "Ganzer Baum"
    assert views[0]["style"] == "classic"
    assert views[0]["collapse"] == EMPTY_COLLAPSE
    # Zweiter Aufruf legt nicht noch eine an.
    assert len(client.get(URL).json()) == 1


def test_default_view_takes_style_from_old_appearance(client):
    # Vor Plan 5 stand die Darstellung in der Einstellung "appearance".
    client.put("/api/settings/appearance", json={"style": "branches", "colors": {}})
    with client.app.state.trees.current.sessionmaker() as session:
        from stammbaum.db.models import Setting

        session.get(Setting, "appearance").value = {"style": "branches", "colors": {}}
        session.commit()
    assert client.get(URL).json()[0]["style"] == "branches"


def test_get_view_includes_positions(client, make_person):
    view_id = default_view_id(client)
    karl = make_person("Karl")
    body = [{"person_id": karl, "x": 10.5, "y": 20, "generation": 0}]
    assert client.put(f"{URL}/{view_id}/positions", json=body).status_code == 204
    view = client.get(f"{URL}/{view_id}").json()
    assert view["positions"] == [
        {"person_id": karl, "x": 10.5, "y": 20.0, "generation": 0, "color": None}
    ]


def test_get_unknown_view_is_404(client):
    assert client.get(f"{URL}/999").status_code == 404


def test_put_positions_upserts_and_keeps_others(client, make_person):
    view_id = default_view_id(client)
    karl, lena = make_person("Karl"), make_person("Lena")
    client.put(
        f"{URL}/{view_id}/positions",
        json=[
            {"person_id": karl, "x": 0, "y": 0, "generation": 0},
            {"person_id": lena, "x": 300, "y": 0, "generation": 1},
        ],
    )
    client.put(
        f"{URL}/{view_id}/positions", json=[{"person_id": karl, "x": 50, "y": 60, "generation": 0}]
    )
    positions = {p["person_id"]: p for p in client.get(f"{URL}/{view_id}").json()["positions"]}
    assert (positions[karl]["x"], positions[karl]["y"]) == (50, 60)
    assert positions[lena]["x"] == 300


def test_put_positions_rejects_unknown_person(client):
    view_id = default_view_id(client)
    response = client.put(
        f"{URL}/{view_id}/positions", json=[{"person_id": 999, "x": 0, "y": 0, "generation": 0}]
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_person"


def test_positions_disappear_with_person(client, make_person):
    view_id = default_view_id(client)
    karl = make_person("Karl")
    client.put(
        f"{URL}/{view_id}/positions", json=[{"person_id": karl, "x": 0, "y": 0, "generation": 0}]
    )
    client.delete(f"/api/persons/{karl}")
    assert client.get(f"{URL}/{view_id}").json()["positions"] == []


def test_create_view(client):
    default_view_id(client)
    response = client.post(URL, json={"name": "Familie Müller", "style": "branches"})
    assert response.status_code == 201
    created = response.json()
    assert created["name"] == "Familie Müller"
    assert created["style"] == "branches"
    assert created["positions"] == []
    assert [v["name"] for v in client.get(URL).json()] == ["Ganzer Baum", "Familie Müller"]


def test_create_view_as_copy(client, make_person):
    source = default_view_id(client)
    karl = make_person("Karl")
    client.put(
        f"{URL}/{source}/positions", json=[{"person_id": karl, "x": 7, "y": 8, "generation": 2}]
    )
    collapse = {"up": [karl], "down": [], "order": [f"up:{karl}"]}
    client.patch(f"{URL}/{source}", json={"collapse": collapse})

    copy = client.post(URL, json={"name": "Kopie", "copy_from": source}).json()
    assert copy["collapse"] == collapse
    assert copy["positions"] == [
        {"person_id": karl, "x": 7.0, "y": 8.0, "generation": 2, "color": None}
    ]
    # Die Kopie ist unabhängig vom Original.
    client.put(
        f"{URL}/{copy['id']}/positions", json=[{"person_id": karl, "x": 1, "y": 1, "generation": 2}]
    )
    assert client.get(f"{URL}/{source}").json()["positions"][0]["x"] == 7


def test_create_view_from_unknown_source_is_404(client):
    assert client.post(URL, json={"name": "X", "copy_from": 999}).status_code == 404


def test_patch_view(client):
    view_id = default_view_id(client)
    response = client.patch(f"{URL}/{view_id}", json={"name": "  Alle  ", "style": "branches"})
    assert response.status_code == 200
    assert response.json()["name"] == "Alle"
    assert response.json()["style"] == "branches"
    # Nicht genannte Felder bleiben.
    assert response.json()["collapse"] == EMPTY_COLLAPSE


def test_view_validation(client):
    view_id = default_view_id(client)
    invalid = [
        {"name": "   "},
        {"name": "x" * 101},
        {"style": "verspielt"},
        {"collapse": {"up": ["a"], "down": [], "order": []}},
    ]
    for body in invalid:
        assert client.patch(f"{URL}/{view_id}", json=body).status_code == 422, body
    assert client.post(URL, json={"name": ""}).status_code == 422


def test_delete_view(client):
    default_view_id(client)
    other = client.post(URL, json={"name": "Zweite"}).json()["id"]
    assert client.delete(f"{URL}/{other}").status_code == 204
    assert client.get(f"{URL}/{other}").status_code == 404


def test_last_view_cannot_be_deleted(client):
    view_id = default_view_id(client)
    response = client.delete(f"{URL}/{view_id}")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "last_view"


def test_backup_contains_views(client, tmp_path):
    view_id = default_view_id(client)
    client.patch(f"{URL}/{view_id}", json={"name": "Wandbild"})
    zip_path = tmp_path / "sicherung.zip"
    zip_path.write_bytes(client.post("/api/backup").content)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract("stammbaum.db", tmp_path / "entpackt")
    connection = sqlite3.connect(tmp_path / "entpackt" / "stammbaum.db")
    try:
        (name,) = connection.execute("SELECT name FROM view").fetchone()
    finally:
        connection.close()
    assert name == "Wandbild"


TEXT = {
    "x": 10,
    "y": 20,
    "text": "Familie Berger\nWandbild 2026",
    "size": "large",
    "bold": True,
    "italic": False,
    "color": None,
    "framed": False,
    "align": "center",
}


def test_text_create_update_delete(client):
    view_id = default_view_id(client)
    response = client.post(f"{URL}/{view_id}/texts", json=TEXT)
    assert response.status_code == 201
    created = response.json()
    assert {k: created[k] for k in TEXT} == {**TEXT, "x": 10.0, "y": 20.0}
    assert client.get(f"{URL}/{view_id}").json()["texts"] == [created]

    changed = {**TEXT, "x": 50, "text": "Neu", "color": "#AA0000", "framed": True}
    updated = client.put(f"{URL}/{view_id}/texts/{created['id']}", json=changed).json()
    assert updated["text"] == "Neu"
    assert updated["color"] == "#aa0000"
    assert updated["framed"] is True

    assert client.delete(f"{URL}/{view_id}/texts/{created['id']}").status_code == 204
    assert client.get(f"{URL}/{view_id}").json()["texts"] == []


def test_text_defaults(client):
    view_id = default_view_id(client)
    created = client.post(f"{URL}/{view_id}/texts", json={"x": 0, "y": 0, "text": "Hallo"}).json()
    assert (created["size"], created["bold"], created["italic"]) == ("medium", False, False)
    assert (created["color"], created["framed"], created["align"]) == (None, False, "left")


def test_text_validation(client):
    view_id = default_view_id(client)
    invalid = [
        {**TEXT, "text": "   "},
        {**TEXT, "text": "x" * 2001},
        {**TEXT, "size": "riesig"},
        {**TEXT, "color": "rot"},
        {**TEXT, "align": "justify"},
    ]
    for body in invalid:
        assert client.post(f"{URL}/{view_id}/texts", json=body).status_code == 422, body


def test_text_of_other_view_is_404(client):
    view_id = default_view_id(client)
    other = client.post(URL, json={"name": "Zweite"}).json()["id"]
    text_id = client.post(f"{URL}/{view_id}/texts", json=TEXT).json()["id"]
    assert client.put(f"{URL}/{other}/texts/{text_id}", json=TEXT).status_code == 404
    assert client.delete(f"{URL}/{other}/texts/{text_id}").status_code == 404
    assert client.post(f"{URL}/999/texts", json=TEXT).status_code == 404


def test_texts_are_copied_and_deleted_with_view(client):
    view_id = default_view_id(client)
    client.post(f"{URL}/{view_id}/texts", json=TEXT)
    copy = client.post(URL, json={"name": "Kopie", "copy_from": view_id}).json()
    assert [t["text"] for t in copy["texts"]] == [TEXT["text"]]
    assert client.delete(f"{URL}/{copy['id']}").status_code == 204
    # Original behält seinen Text
    assert len(client.get(f"{URL}/{view_id}").json()["texts"]) == 1


# --- Kartenfarbe je Ansicht (Plan 6, Schritt 3b) ---


def _place(client, view, *persons):
    client.put(
        f"{URL}/{view}/positions",
        json=[{"person_id": p, "x": 0, "y": 0, "generation": 0} for p in persons],
    )


def _colors(client, view) -> dict[int, str | None]:
    return {p["person_id"]: p["color"] for p in client.get(f"{URL}/{view}").json()["positions"]}


def test_set_and_clear_card_color(client, make_person):
    view = default_view_id(client)
    karl, hedwig, lena = make_person("Karl"), make_person("Hedwig"), make_person("Lena")
    _place(client, view, karl, hedwig, lena)

    body = {"person_ids": [karl, hedwig], "color": "#AA3300"}
    assert client.put(f"{URL}/{view}/colors", json=body).status_code == 204
    assert _colors(client, view) == {karl: "#aa3300", hedwig: "#aa3300", lena: None}

    client.put(f"{URL}/{view}/colors", json={"person_ids": [karl], "color": None})
    assert _colors(client, view)[karl] is None


def test_moving_a_card_keeps_its_color(client, make_person):
    view = default_view_id(client)
    karl = make_person("Karl")
    _place(client, view, karl)
    client.put(f"{URL}/{view}/colors", json={"person_ids": [karl], "color": "#123456"})
    _place(client, view, karl)  # Ziehen speichert Positionen ohne Farbe
    assert _colors(client, view) == {karl: "#123456"}


def test_card_color_validation(client, make_person):
    view = default_view_id(client)
    karl, unplaced = make_person("Karl"), make_person("Ohne Platz")
    _place(client, view, karl)
    url = f"{URL}/{view}/colors"
    assert client.put(url, json={"person_ids": [karl], "color": "rot"}).status_code == 422
    assert client.put(url, json={"person_ids": [unplaced], "color": "#123456"}).status_code == 422
    assert (
        client.put(f"{URL}/999/colors", json={"person_ids": [], "color": None}).status_code == 404
    )


def test_card_colors_are_copied_with_view(client, make_person):
    view = default_view_id(client)
    karl = make_person("Karl")
    _place(client, view, karl)
    client.put(f"{URL}/{view}/colors", json={"person_ids": [karl], "color": "#123456"})
    copy = client.post(URL, json={"name": "Kopie", "copy_from": view}).json()
    assert copy["positions"][0]["color"] == "#123456"

"""Hintergrundbild je Ansicht (Plan 6, Schritt 5)."""

import io

from PIL import Image

URL = "/api/views"


def image_bytes(fmt="PNG", size=(400, 300)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "green").save(buffer, fmt)
    return buffer.getvalue()


def view_id(client) -> int:
    return client.get(URL).json()[0]["id"]


def files(tree_paths) -> list[str]:
    folder = tree_paths.photo_dir
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def test_view_without_background(client):
    view = client.get(f"{URL}/{view_id(client)}").json()
    assert view["background_url"] is None
    assert view["background_opacity"] == 0.4


def test_upload_get_and_delete_background(client, tree_paths):
    vid = view_id(client)
    response = client.put(f"{URL}/{vid}/background", content=image_bytes())
    assert response.status_code == 200
    url = response.json()["background_url"]
    assert url.startswith(f"/api/views/{vid}/background?v=")

    image = client.get(url)
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert len(files(tree_paths)) == 1  # liegt bei den Fotos → kommt in jede Sicherung

    # Ersetzen räumt das alte Bild weg
    client.put(f"{URL}/{vid}/background", content=image_bytes("JPEG"))
    assert len(files(tree_paths)) == 1

    assert client.delete(f"{URL}/{vid}/background").status_code == 204
    assert client.get(f"{URL}/{vid}").json()["background_url"] is None
    assert files(tree_paths) == []
    assert client.get(f"{URL}/{vid}/background").status_code == 404


def test_large_background_is_scaled_down(client, tree_paths):
    vid = view_id(client)
    client.put(f"{URL}/{vid}/background", content=image_bytes(size=(6000, 1000)))
    with Image.open(tree_paths.photo_dir / files(tree_paths)[0]) as stored:
        assert stored.size == (4096, 683)


def test_invalid_background_is_rejected(client, tree_paths):
    vid = view_id(client)
    assert client.put(f"{URL}/{vid}/background", content=b"kein Bild").status_code == 422
    assert client.put(f"{URL}/999/background", content=image_bytes()).status_code == 404
    assert files(tree_paths) == []


def test_background_opacity(client):
    vid = view_id(client)
    assert (
        client.patch(f"{URL}/{vid}", json={"background_opacity": 0.7}).json()["background_opacity"]
        == 0.7
    )
    assert client.patch(f"{URL}/{vid}", json={"background_opacity": 1.5}).status_code == 422
    assert client.patch(f"{URL}/{vid}", json={"background_opacity": 0}).status_code == 422


def test_copy_and_delete_view_with_background(client, tree_paths):
    vid = view_id(client)
    client.put(f"{URL}/{vid}/background", content=image_bytes())
    client.patch(f"{URL}/{vid}", json={"background_opacity": 0.6})
    copy = client.post(URL, json={"name": "Kopie", "copy_from": vid}).json()
    # Eigene Datei für die Kopie – Löschen der einen lässt die andere unberührt
    assert copy["background_url"].startswith(f"/api/views/{copy['id']}/background")
    assert copy["background_opacity"] == 0.6
    assert len(files(tree_paths)) == 2

    assert client.delete(f"{URL}/{copy['id']}").status_code == 204
    assert len(files(tree_paths)) == 1
    assert client.get(client.get(f"{URL}/{vid}").json()["background_url"]).status_code == 200

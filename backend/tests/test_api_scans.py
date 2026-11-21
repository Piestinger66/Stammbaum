"""Scans zu Belegen (Plan 18, Tranche B)."""

import io

import pytest
from PIL import Image

from stammbaum.services import restore
from stammbaum.services.backup import create_backup
from stammbaum.services.scans import MAX_SCANS


def image_bytes(fmt="JPEG", size=(1200, 800), exif=None):
    buffer = io.BytesIO()
    kwargs = {"exif": exif} if exif is not None else {}
    Image.new("RGB", size, "white").save(buffer, format=fmt, **kwargs)
    return buffer.getvalue()


@pytest.fixture
def citation(client, make_person):
    source = client.post("/api/sources", json={"title": "Taufbuch"}).json()["id"]
    response = client.post(
        "/api/citations", json={"source_id": source, "person_id": make_person(), "fact": "birth"}
    )
    return response.json()["id"]


def upload(client, citation_id, data, content_type="image/jpeg"):
    return client.post(
        f"/api/citations/{citation_id}/scans",
        content=data,
        headers={"Content-Type": content_type},
    )


def scan_files(tree_paths):
    folder = tree_paths.photo_dir
    return (
        sorted(p.name for p in folder.iterdir() if p.name.startswith("sc"))
        if folder.is_dir()
        else []
    )


def test_upload_and_fetch_scan(client, citation, tree_paths):
    response = upload(client, citation, image_bytes())
    assert response.status_code == 200, response.text
    images = response.json()["images"]
    assert len(images) == 1
    full = client.get(images[0]["url"])
    thumb = client.get(images[0]["thumb_url"])
    assert full.status_code == 200 and full.headers["content-type"] == "image/jpeg"
    assert full.headers["x-content-type-options"] == "nosniff"
    with Image.open(io.BytesIO(full.content)) as img:
        assert img.size == (1200, 800)  # volle Auflösung bleibt – Dokument soll lesbar sein
    with Image.open(io.BytesIO(thumb.content)) as img:
        assert max(img.size) == 320 and img.size[0] > img.size[1]  # Seitenverhältnis bleibt
    assert len(scan_files(tree_paths)) == 2

    listed = client.get(
        f"/api/persons/{client.get(f'/api/citations/{citation}').json()['person_id']}/citations"
    )
    assert len(listed.json()[0]["images"]) == 1


def test_metadata_is_removed(client, citation):
    exif = Image.Exif()
    exif[0x010F] = "Kamera mit GPS"
    images = upload(client, citation, image_bytes(exif=exif)).json()["images"]
    with Image.open(io.BytesIO(client.get(images[0]["url"]).content)) as img:
        assert not img.getexif()


def test_several_scans_in_order(client, citation):
    upload(client, citation, image_bytes("PNG"))
    images = upload(client, citation, image_bytes("WEBP")).json()["images"]
    assert [client.get(i["url"]).headers["content-type"] for i in images] == [
        "image/png",
        "image/webp",
    ]


def test_invalid_scan_is_rejected(client, citation, tree_paths):
    response = upload(client, citation, b"%PDF-1.7 kein Bild")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_image"
    assert scan_files(tree_paths) == []


def test_too_many_scans(client, citation, monkeypatch):
    monkeypatch.setattr("stammbaum.services.scans.MAX_SCANS", 1)
    assert upload(client, citation, image_bytes()).status_code == 200
    response = upload(client, citation, image_bytes())
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_scans"
    assert MAX_SCANS >= 20


def test_scan_of_unknown_citation(client):
    assert upload(client, 999, image_bytes()).status_code == 404


def test_delete_scan_removes_files(client, citation, tree_paths):
    first = upload(client, citation, image_bytes())
    scan_id = first.json()["images"][0]["id"]
    upload(client, citation, image_bytes())
    response = client.delete(f"/api/citations/{citation}/scans/{scan_id}")
    assert response.status_code == 200
    assert len(response.json()["images"]) == 1
    assert len(scan_files(tree_paths)) == 2  # ein Scan übrig (Original + Vorschau)
    assert client.get(f"/api/scans/{scan_id}").status_code == 404


def test_delete_scan_of_other_citation_is_404(client, citation, make_person):
    scan_id = upload(client, citation, image_bytes()).json()["images"][0]["id"]
    source = client.post("/api/sources", json={"title": "Andere"}).json()["id"]
    other = client.post(
        "/api/citations", json={"source_id": source, "person_id": make_person(), "fact": "name"}
    ).json()["id"]
    assert client.delete(f"/api/citations/{other}/scans/{scan_id}").status_code == 404


@pytest.mark.parametrize("what", ["citation", "person", "family"])
def test_deleting_owner_removes_scan_files(client, make_person, tree_paths, what):
    a, b = make_person("Karl"), make_person("Hedwig")
    family = client.post("/api/families", json={"partner1_id": a, "partner2_id": b}).json()["id"]
    source = client.post("/api/sources", json={"title": "Q"}).json()["id"]
    owner = (
        {"family_id": family, "fact": "marriage"}
        if what == "family"
        else {"person_id": a, "fact": "birth"}
    )
    citation = client.post("/api/citations", json={"source_id": source, **owner}).json()["id"]
    upload(client, citation, image_bytes())
    assert len(scan_files(tree_paths)) == 2

    url = {
        "citation": f"/api/citations/{citation}",
        "person": f"/api/persons/{a}",
        "family": f"/api/families/{family}",
    }[what]
    assert client.delete(url).status_code == 204
    assert scan_files(tree_paths) == []


def test_scans_survive_backup_and_restore(client, citation, tree_paths):
    upload(client, citation, image_bytes())
    before = scan_files(tree_paths)
    engine = client.app.state.trees.current.engine
    backup = create_backup(engine, tree_paths.backup_dir, tree_paths.photo_dir)

    client.delete(f"/api/citations/{citation}")
    assert scan_files(tree_paths) == []

    restore.restore_backup(engine, tree_paths, tree_paths.backup_dir / backup)
    assert scan_files(tree_paths) == before
    images = client.get(f"/api/citations/{citation}").json()["images"]
    assert client.get(images[0]["url"]).status_code == 200

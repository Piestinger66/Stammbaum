import io

import pytest
from PIL import Image

from stammbaum.db.models import Person
from stammbaum.errors import DomainError
from stammbaum.services import photos
from stammbaum.services.photos import (
    THUMB_SIZE,
    Crop,
    crop_from_gedcom,
    default_crop,
    delete_photo,
    photo_file,
    photo_url,
    save_photo,
    set_crop,
    store_photo,
)


def image_bytes(fmt="JPEG", size=(400, 300), exif=None, color="red"):
    buffer = io.BytesIO()
    image = Image.new("RGB", size, color)
    kwargs = {"exif": exif} if exif is not None else {}
    image.save(buffer, format=fmt, **kwargs)
    return buffer.getvalue()


@pytest.fixture
def person(session):
    p = Person(given_names="Anna", surname="Schmidt")
    session.add(p)
    session.commit()
    return p


@pytest.fixture
def photo_dir(tree_paths):
    return tree_paths.photo_dir


# --- Dienst -------------------------------------------------------------------------------


@pytest.mark.parametrize("fmt, ext", [("JPEG", "jpg"), ("PNG", "png"), ("WEBP", "webp")])
def test_save_valid_image(session, person, photo_dir, fmt, ext):
    save_photo(session, person, image_bytes(fmt), photo_dir)
    assert person.photo_path.startswith(f"{person.id}-")
    assert person.photo_path.endswith(f".{ext}")
    full = photo_file(person, photo_dir, "full")
    thumb = photo_file(person, photo_dir, "thumb")
    assert full.is_file()
    with Image.open(full) as original:
        assert original.size == (400, 300)  # volle Auflösung bleibt
    with Image.open(thumb) as preview:
        assert preview.size == (THUMB_SIZE, THUMB_SIZE)
        assert preview.format == "JPEG"


@pytest.mark.parametrize(
    "data",
    [b"kein Bild", image_bytes("GIF"), image_bytes("JPEG")[:200]],
    ids=["text", "gif", "abgeschnitten"],
)
def test_rejects_invalid_image(session, person, photo_dir, data):
    with pytest.raises(DomainError) as exc:
        save_photo(session, person, data, photo_dir)
    assert exc.value.code == "invalid_image"
    assert person.photo_path is None


def test_rejects_too_many_bytes(session, person, photo_dir, monkeypatch):
    monkeypatch.setattr(photos, "MAX_BYTES", 100)
    with pytest.raises(DomainError) as exc:
        save_photo(session, person, image_bytes(), photo_dir)
    assert exc.value.code == "image_too_large"


def test_rejects_too_many_pixels(session, person, photo_dir, monkeypatch):
    monkeypatch.setattr(photos, "MAX_PIXELS", 1000)
    with pytest.raises(DomainError) as exc:
        save_photo(session, person, image_bytes(size=(100, 100)), photo_dir)
    assert exc.value.code == "image_too_large"


def test_strips_metadata_and_applies_orientation(session, person, photo_dir):
    exif = Image.Exif()
    exif[0x0112] = 6  # Ausrichtung: um 90° drehen
    exif[0x8825] = {1: "N", 2: (52.0, 31.0, 12.0)}  # GPS-Block
    save_photo(session, person, image_bytes(size=(400, 300), exif=exif), photo_dir)
    with Image.open(photo_file(person, photo_dir, "full")) as stored:
        assert stored.size == (300, 400)  # gedreht
        assert len(stored.getexif()) == 0  # keine Metadaten mehr


def test_new_photo_replaces_old(session, person, photo_dir):
    save_photo(session, person, image_bytes(), photo_dir)
    old_full = photo_file(person, photo_dir, "full")
    old_thumb = photo_file(person, photo_dir, "thumb")
    save_photo(session, person, image_bytes("PNG"), photo_dir)
    assert not old_full.exists()
    assert not old_thumb.exists()
    assert sorted(p.name for p in photo_dir.iterdir()) == sorted(
        [photo_file(person, photo_dir, "full").name, photo_file(person, photo_dir, "thumb").name]
    )


def test_delete_photo(session, person, photo_dir):
    save_photo(session, person, image_bytes(), photo_dir)
    delete_photo(session, person, photo_dir)
    assert person.photo_path is None
    assert list(photo_dir.iterdir()) == []


def test_manipulated_path_is_not_used(session, person, photo_dir, tree_paths):
    tree_paths.data_dir.joinpath("geheim.txt").write_text("x")
    person.photo_path = "../geheim.txt"
    assert photo_file(person, photo_dir, "full") is None
    delete_photo(session, person, photo_dir)
    assert tree_paths.data_dir.joinpath("geheim.txt").exists()


# --- API ----------------------------------------------------------------------------------


def upload(client, person_id, data=None, content_type="image/jpeg", **headers):
    return client.put(
        f"/api/persons/{person_id}/photo",
        content=data if data is not None else image_bytes(),
        headers={"Content-Type": content_type, **headers},
    )


def test_api_upload_and_fetch(client, make_person):
    pid = make_person()
    response = upload(client, pid)
    assert response.status_code == 200, response.text
    url = response.json()["photo_url"]
    assert url.startswith(f"/api/persons/{pid}/photo?v=")

    thumb = client.get(f"/api/persons/{pid}/photo?size=thumb")
    assert thumb.status_code == 200
    assert thumb.headers["content-type"] == "image/jpeg"
    assert thumb.headers["x-content-type-options"] == "nosniff"
    full = client.get(f"/api/persons/{pid}/photo")
    assert full.status_code == 200
    with Image.open(io.BytesIO(full.content)) as image:
        assert image.size == (400, 300)


def test_api_png_content_type(client, make_person):
    pid = make_person()
    upload(client, pid, image_bytes("PNG"), "image/png")
    assert client.get(f"/api/persons/{pid}/photo").headers["content-type"] == "image/png"


def test_api_missing_photo_and_person(client, make_person):
    pid = make_person()
    assert client.get(f"/api/persons/{pid}/photo").status_code == 404
    assert client.get("/api/persons/999/photo").status_code == 404
    assert upload(client, 999).status_code == 404


def test_api_invalid_image(client, make_person):
    response = upload(client, make_person(), b"kein Bild")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_image"


def test_api_too_large_while_reading(client, make_person, monkeypatch):
    monkeypatch.setattr(photos, "MAX_BYTES", 100)
    response = upload(client, make_person())
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "image_too_large"


def test_api_delete_photo(client, make_person):
    pid = make_person()
    upload(client, pid)
    assert client.delete(f"/api/persons/{pid}/photo").status_code == 204
    assert client.get(f"/api/persons/{pid}").json()["photo_url"] is None


def test_api_foreign_origin_rejected(client, make_person):
    response = upload(client, make_person(), Origin="https://evil.example")
    assert response.status_code == 403


def test_updating_person_keeps_photo(client, make_person):
    pid = make_person()
    url = upload(client, pid).json()["photo_url"]
    response = client.put(f"/api/persons/{pid}", json={"given_names": "Neu", "surname": "Name"})
    assert response.json()["photo_url"] == url


def test_deleting_person_removes_files(client, make_person, tree_paths):
    pid = make_person()
    upload(client, pid)
    assert client.delete(f"/api/persons/{pid}").status_code == 204
    assert list(tree_paths.photo_dir.iterdir()) == []


# --- Ausschnitt fürs Vorschaubild -------------------------------------------------------


def quadrant_image(size=(400, 300)):
    """Linke Hälfte rot, rechte Hälfte blau – so lässt sich der Ausschnitt nachprüfen."""
    image = Image.new("RGB", size, "red")
    image.paste("blue", (size[0] // 2, 0, size[0], size[1]))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def thumb_color(person, photo_dir):
    with Image.open(photo_file(person, photo_dir, "thumb")) as thumb:
        return thumb.convert("RGB").getpixel((THUMB_SIZE // 2, THUMB_SIZE // 2))


def test_upload_sets_default_crop(session, person, photo_dir):
    # 2/3 der kürzeren Seite, waagerecht mittig, oben mit 10 % Abstand (Gesichter sitzen oben).
    save_photo(session, person, image_bytes(size=(400, 300)), photo_dir)
    assert (person.photo_crop_left, person.photo_crop_top, person.photo_crop_size) == (
        100,
        30,
        200,
    )
    assert default_crop(1000, 3000) == Crop(left=166, top=300, size=667)


def test_set_crop_rebuilds_thumbnail_with_new_name(session, person, photo_dir):
    save_photo(session, person, quadrant_image(), photo_dir)
    old_url = photo_url(person)
    old_thumb = photo_file(person, photo_dir, "thumb")
    set_crop(session, person, Crop(left=0, top=0, size=150), photo_dir)  # nur Rot
    assert thumb_color(person, photo_dir) == pytest.approx((254, 0, 0), abs=3)
    set_crop(session, person, Crop(left=250, top=100, size=150), photo_dir)  # nur Blau
    assert thumb_color(person, photo_dir)[2] > 250
    assert photo_url(person) != old_url  # neuer Token → Browser lädt neu
    assert not old_thumb.exists()
    assert len(list(photo_dir.iterdir())) == 2
    assert (person.photo_crop_left, person.photo_crop_top, person.photo_crop_size) == (
        250,
        100,
        150,
    )


@pytest.mark.parametrize(
    "crop",
    [
        Crop(left=-1, top=0, size=100),
        Crop(left=0, top=0, size=301),  # höher als das Bild
        Crop(left=300, top=0, size=150),  # ragt rechts heraus
        Crop(left=0, top=0, size=10),  # zu klein für ein brauchbares Vorschaubild
    ],
)
def test_rejects_invalid_crop(session, person, photo_dir, crop):
    save_photo(session, person, image_bytes(size=(400, 300)), photo_dir)
    with pytest.raises(DomainError) as exc:
        set_crop(session, person, crop, photo_dir)
    assert exc.value.code == "invalid_crop"


def test_crop_without_photo(session, person, photo_dir):
    with pytest.raises(DomainError) as exc:
        set_crop(session, person, Crop(left=0, top=0, size=100), photo_dir)
    assert exc.value.code == "no_photo"


def test_delete_photo_clears_crop(session, person, photo_dir):
    save_photo(session, person, image_bytes(), photo_dir)
    delete_photo(session, person, photo_dir)
    assert person.photo_crop_size is None


def test_api_crop(client, make_person):
    pid = make_person()
    first = upload(client, pid, image_bytes(size=(400, 300))).json()
    assert first["photo_crop"] == {"left": 100, "top": 30, "size": 200}
    response = client.put(
        f"/api/persons/{pid}/photo/crop", json={"left": 10, "top": 20, "size": 150}
    )
    assert response.status_code == 200, response.text
    assert response.json()["photo_crop"] == {"left": 10, "top": 20, "size": 150}
    assert response.json()["photo_url"] != first["photo_url"]
    invalid = client.put(f"/api/persons/{pid}/photo/crop", json={"left": 0, "top": 0, "size": 999})
    assert invalid.status_code == 422
    assert invalid.json()["detail"]["code"] == "invalid_crop"


def test_api_crop_without_photo(client, make_person):
    response = client.put(
        f"/api/persons/{make_person()}/photo/crop", json={"left": 0, "top": 0, "size": 100}
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "no_photo"


# --- Import (Plan 14): speichern ohne commit, Ausschnitt aus GEDCOM-CROP -------------------


def test_store_photo_does_not_commit(session, person, photo_dir):
    # Der GEDCOM-Import speichert viele Fotos in einem Zug und committet erst am Ende.
    store_photo(person, quadrant_image(), photo_dir, crop=lambda w, h: Crop(200, 0, 100))
    assert person.photo_path is not None
    assert (person.photo_crop_left, person.photo_crop_top, person.photo_crop_size) == (200, 0, 100)
    assert thumb_color(person, photo_dir)[2] > 250  # Ausschnitt rechts = blau (JPEG rundet)
    session.rollback()
    assert session.get(Person, person.id).photo_path is None


def test_store_photo_uses_default_crop(session, person, photo_dir):
    store_photo(person, image_bytes(size=(400, 300)), photo_dir)
    assert (person.photo_crop_size, person.photo_crop_left) == (200, 100)


def test_store_photo_checks_image(person, photo_dir):
    with pytest.raises(DomainError):
        store_photo(person, image_bytes("GIF"), photo_dir)
    assert list(photo_dir.glob("*")) == []


@pytest.mark.parametrize(
    "rect, expected",
    [
        # Rechteck 100×200 ab (50, 20): Quadrat 100, senkrecht mittig im Rechteck
        ((20, 50, 200, 100), Crop(left=50, top=70, size=100)),
        # breites Rechteck: Quadrat waagerecht mittig
        ((0, 0, 100, 300), Crop(left=100, top=0, size=100)),
        # fehlende Werte: ab 0 bis zum Bildrand → ganzes Bild 400×300 → Quadrat 300 mittig
        ((None, None, None, None), Crop(left=50, top=0, size=300)),
        # ragt über den Rand hinaus: wird am Bild abgeschnitten (Rest 100×100)
        ((200, 300, 500, 500), Crop(left=300, top=200, size=100)),
    ],
)
def test_crop_from_gedcom(rect, expected):
    top, left, height, width = rect
    assert crop_from_gedcom(400, 300, top=top, left=left, height=height, width=width) == expected


@pytest.mark.parametrize(
    "rect",
    [(0, 0, 10, 10), (500, 0, 100, 100), (0, 0, 0, 100), (-5, 0, 100, 100)],
    ids=["zu-klein", "ausserhalb", "null", "negativ"],
)
def test_crop_from_gedcom_falls_back_to_default(rect):
    top, left, height, width = rect
    result = crop_from_gedcom(400, 300, top=top, left=left, height=height, width=width)
    assert result == default_crop(400, 300)

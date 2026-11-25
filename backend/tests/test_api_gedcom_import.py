"""Neuer Stammbaum aus einer GEDCOM-Datei (Plan 12, Schritt 5)."""

import io
import zipfile
from pathlib import Path

import pytest
from apiclient import api_client
from PIL import Image

from stammbaum.config import TreePaths
from stammbaum.main import create_app
from stammbaum.services.gedcom_media import UPLOADED
from stammbaum.trees import get_tree

GEDCOM = "\n".join(
    [
        "0 HEAD",
        "1 SOUR TEST",
        "2 NAME Testprogramm",
        "1 CHAR UTF-8",
        "0 @I1@ INDI",
        "1 NAME Karl /Berger/",
        "1 SEX M",
        "1 BIRT",
        "2 DATE (im Krieg)",
        "1 CHR",
        "2 DATE 3 MAY 1919",
        "0 @I2@ INDI",
        "1 NAME Lena /Berger/",
        "1 OBJE",
        "2 FILE lena.jpg",
        "0 @F1@ FAM",
        "1 HUSB @I1@",
        "1 CHIL @I2@",
        "1 CHIL @I9@",
        "0 TRLR",
        "",
    ]
).encode()


def _tree_folders(settings):
    return sorted(p.name for p in settings.trees_dir.iterdir())


def _no_leftovers(settings):
    leftovers = [p.name for p in settings.data_dir.iterdir() if p.name.startswith("upload-")]
    for tree in settings.trees_dir.iterdir():
        leftovers += [p.name for p in tree.iterdir() if p.name.startswith("gedcom-")]
    assert leftovers == []


def _post(client, content, name="Import"):
    return client.post("/api/trees/from-gedcom", params={"name": name}, content=content)


def test_create_from_gedcom(client, settings):
    response = _post(client, GEDCOM)
    assert response.status_code == 201, response.text
    body = response.json()
    tree = body["tree"]
    assert tree["name"] == "Import" and tree["current"] is False
    assert body["report"] == {
        "persons": 2,
        "families": 1,
        "encoding": "UTF-8",
        "source": "Testprogramm",
        "in_notes": {"Geburt": 1, "Taufe": 1, "Datei": 1},
        "dates": ["Karl Berger: Geburt „(im Krieg)“"],
        "not_imported": [f"Lena Berger: Foto „lena.jpg“ – {UPLOADED}"],
        "problems": ["Familie @F1@: Verweis @I9@ führt ins Leere."],
        "photos": 0,
        "sources": 0,
        "citations": 0,
        "scans": 0,
        "tasks": 0,
    }

    paths = TreePaths(get_tree(settings, tree["id"]).path)
    assert paths.db_path.is_file() and paths.photo_dir.is_dir()
    client.post(f"/api/trees/{tree['id']}/open")
    persons = client.get("/api/persons").json()
    assert [p["given_names"] for p in persons] == ["Karl", "Lena"]
    assert persons[0]["notes"] == "Geburt: (im Krieg)\nTaufe: 03.05.1919"
    families = client.get("/api/families").json()
    assert [c["child_id"] for c in families[0]["children"]] == [persons[1]["id"]]
    _no_leftovers(settings)


def test_open_tree_is_untouched(client, make_person, settings):
    make_person("Anna", "Alt")
    assert _post(client, GEDCOM).status_code == 201
    assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Anna"]


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (b"kaputt", "invalid_gedcom"),
        (b"", "invalid_gedcom"),
        (b"0 HEAD\n1 CHAR UTF-8\n0 TRLR\n", "gedcom_empty"),
    ],
)
def test_bad_files_leave_nothing(client, settings, content, code):
    before = _tree_folders(settings)
    response = _post(client, content)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == code
    assert _tree_folders(settings) == before
    _no_leftovers(settings)


def test_failure_while_building_leaves_nothing(client, settings, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("kaputt")

    monkeypatch.setattr("stammbaum.workspace.import_gedcom", boom)
    before = _tree_folders(settings)
    response = _post(client, GEDCOM)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "gedcom_import_failed"
    assert _tree_folders(settings) == before
    _no_leftovers(settings)


def test_name_is_checked_before_upload(client, settings):
    before = _tree_folders(settings)
    response = _post(client, GEDCOM, name="MEIN STAMMBAUM")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "name_taken"
    assert _tree_folders(settings) == before


# --- Fotos (Plan 14): Einmal-Kennung aus dem Dialog, ZIP-Upload ---------------------------------


def _image() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (120, 90), "green").save(buffer, format="JPEG")
    return buffer.getvalue()


PHOTO_GEDCOM = b"".join(
    line + b"\n"
    for line in (
        b"0 HEAD",
        b"1 CHAR UTF-8",
        b"0 @I1@ INDI",
        b"1 NAME Lena /Berger/",
        b"1 OBJE",
        b"2 FILE fotos/lena.jpg",
        b"0 TRLR",
    )
)


def _photo_of_first_person(client, tree_id):
    client.post(f"/api/trees/{tree_id}/open")
    (person,) = client.get("/api/persons").json()
    return person["photo_url"]


@pytest.fixture
def window_client(settings):
    """Client wie im Programmfenster: mit (unechtem) Öffnen-Dialog."""
    chosen: list[Path | None] = [None]
    app = create_app(settings, open_dialog=lambda _start, _types: chosen[0])
    client = api_client(app)
    client.choose = lambda path: chosen.__setitem__(0, path)
    yield client
    app.state.trees.close()


@pytest.fixture
def loose_ged(tmp_path):
    folder = tmp_path / "ahnen"
    (folder / "fotos").mkdir(parents=True)
    (folder / "fotos" / "lena.jpg").write_bytes(_image())
    (folder / "familie.ged").write_bytes(PHOTO_GEDCOM)
    return folder / "familie.ged"


def test_picked_ged_finds_photos_next_to_it(window_client, settings, loose_ged):
    window_client.choose(loose_ged)
    token = window_client.post("/api/files/pick-gedcom").json()["token"]
    response = window_client.post(
        "/api/trees/from-gedcom", params={"name": "Mit Fotos", "pick": token}
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["report"]["photos"] == 1 and body["report"]["not_imported"] == []
    assert _photo_of_first_person(window_client, body["tree"]["id"]) is not None
    assert loose_ged.read_bytes() == PHOTO_GEDCOM  # Quelle bleibt unberührt
    _no_leftovers(settings)


def test_pick_token_is_single_use(window_client, loose_ged):
    window_client.choose(loose_ged)
    token = window_client.post("/api/files/pick-gedcom").json()["token"]
    params = {"name": "Erster", "pick": token}
    assert window_client.post("/api/trees/from-gedcom", params=params).status_code == 201
    params = {"name": "Zweiter", "pick": token}
    response = window_client.post("/api/trees/from-gedcom", params=params)
    assert response.status_code == 410
    assert response.json()["detail"]["code"] == "pick_expired"


def test_taken_name_keeps_token(window_client, loose_ged):
    # Erst den Namen prüfen – sonst wäre die Auswahl verbraucht, nur weil der Name vergeben ist.
    window_client.choose(loose_ged)
    token = window_client.post("/api/files/pick-gedcom").json()["token"]
    params = {"name": "MEIN STAMMBAUM", "pick": token}
    assert window_client.post("/api/trees/from-gedcom", params=params).status_code == 422
    params = {"name": "Frei", "pick": token}
    assert window_client.post("/api/trees/from-gedcom", params=params).status_code == 201


def test_uploaded_zip_brings_photos(client, settings):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("gedcom.ged", PHOTO_GEDCOM)
        zf.writestr("fotos/lena.jpg", _image())
    response = _post(client, archive.getvalue(), name="Aus ZIP")
    assert response.status_code == 201, response.text
    assert response.json()["report"]["photos"] == 1
    assert _photo_of_first_person(client, response.json()["tree"]["id"]) is not None
    _no_leftovers(settings)


def test_bad_zip_leaves_nothing(client, settings):
    before = _tree_folders(settings)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("bild.jpg", _image())
    response = _post(client, archive.getvalue())
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "gedcom_zip_no_ged"
    assert _tree_folders(settings) == before
    _no_leftovers(settings)

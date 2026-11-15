"""Neuer Stammbaum aus einer GEDCOM-Datei (Plan 12, Schritt 5)."""

import pytest

from stammbaum.config import TreePaths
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

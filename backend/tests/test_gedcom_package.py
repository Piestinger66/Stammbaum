"""GEDCOM-Export mit Fotos als ZIP (5.5.1) oder GEDZIP (7.0) – Plan 16, Tranche B."""

import io
import zipfile

import pytest
from apiclient import api_client
from PIL import Image
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Person
from stammbaum.db.session import make_engine
from stammbaum.main import create_app
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_media import open_import_source
from stammbaum.services.gedcom_package import available_photos, write_package
from stammbaum.services.gedcom_read import read_gedcom
from stammbaum.services.photos import crop_of

OLD = {"deceased": True}  # gilt nicht als lebend


def jpeg() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (400, 300), "red").save(buffer, format="JPEG")
    return buffer.getvalue()


def upload(client, person_id):
    response = client.put(
        f"/api/persons/{person_id}/photo",
        content=jpeg(),
        headers={"Content-Type": "image/jpeg"},
    )
    assert response.status_code == 200, response.text


# --- Bausteine ------------------------------------------------------------------------------------


def test_available_photos_only_existing_valid_files(tmp_path):
    (tmp_path / "1-abcdef12.jpg").write_bytes(b"x")
    persons = [
        Person(id=1, photo_path="1-abcdef12.jpg"),
        Person(id=2, photo_path="2-00000000.jpg"),  # Datei fehlt
        Person(id=3, photo_path="../geheim.jpg"),  # manipulierter Name
        Person(id=4, photo_path=None),
    ]
    assert available_photos(persons, tmp_path) == {"1-abcdef12.jpg"}


@pytest.mark.parametrize(("kind", "ged_name"), [("zip", "stammbaum.ged"), ("gdz", "gedcom.ged")])
def test_write_package_layout(tmp_path, kind, ged_name):
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    (photo_dir / "1-abcdef12.jpg").write_bytes(b"bild")
    (photo_dir / "2-00000000.jpg").write_bytes(b"nicht verwiesen")
    target = tmp_path / f"export.{kind}"
    write_package(target, "0 HEAD\n0 TRLR\n", ["1-abcdef12.jpg"], photo_dir, kind)
    with zipfile.ZipFile(target) as archive:
        assert sorted(archive.namelist()) == sorted([ged_name, "photos/1-abcdef12.jpg"])
        assert archive.read(ged_name) == b"0 HEAD\n0 TRLR\n"
        assert archive.getinfo("photos/1-abcdef12.jpg").compress_type == zipfile.ZIP_STORED


def test_write_package_never_reads_outside_the_photo_dir(tmp_path):
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    (tmp_path / "geheim.jpg").write_bytes(b"geheim")
    target = tmp_path / "export.zip"
    write_package(target, "0 HEAD\n", ["../geheim.jpg"], photo_dir, "zip")
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["stammbaum.ged"]


# --- API: Download ------------------------------------------------------------------------------


def test_download_without_photos_stays_plain_gedcom(client, make_person):
    make_person("Karl", "Berger", **OLD)
    response = client.get("/api/export/gedcom?version=7.0&anonymize_living=false")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert 'filename="stammbaum.ged"' in response.headers["content-disposition"]
    assert "2 VERS 7.0" in response.text
    assert response.headers["x-stammbaum-fotos"] == "0"


@pytest.mark.parametrize(
    ("version", "name", "ged_name"),
    [("5.5.1", "stammbaum.zip", "stammbaum.ged"), ("7.0", "stammbaum.gdz", "gedcom.ged")],
)
def test_download_with_photos_is_an_archive(client, make_person, version, name, ged_name):
    pid = make_person("Karl", "Berger", **OLD)
    upload(client, pid)
    make_person("Ohne", "Foto", **OLD)
    response = client.get(
        f"/api/export/gedcom?version={version}&photos=true&anonymize_living=false"
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert f'filename="{name}"' in response.headers["content-disposition"]
    assert response.headers["x-stammbaum-fotos"] == "1"
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        assert ged_name in names
        photos = [n for n in names if n.startswith("photos/")]
        assert len(photos) == 1 and not photos[0].endswith(".thumb.jpg")
        assert photos[0] in archive.read(ged_name).decode("utf-8")


def test_living_person_photo_stays_out_of_the_archive(client, make_person):
    pid = make_person("Lena", "Berger")  # ohne Daten → gilt als lebend
    upload(client, pid)
    response = client.get("/api/export/gedcom?version=7.0&photos=true")  # Standard: anonymisiert
    assert response.headers["x-stammbaum-fotos"] == "0"
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        assert archive.namelist() == ["gedcom.ged"]
        assert "Lena" not in archive.read("gedcom.ged").decode("utf-8")


def test_unknown_version_is_refused(client):
    assert client.get("/api/export/gedcom?version=6.0").status_code == 422


def test_default_download_is_unchanged(client, make_person):
    make_person("Karl", "Berger", **OLD)
    response = client.get("/api/export/gedcom")
    assert "2 VERS 5.5.1" in response.text
    assert 'filename="stammbaum.ged"' in response.headers["content-disposition"]


# --- Rundreise über die API ---------------------------------------------------------------------


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_archive_round_trip_keeps_photo_and_crop(client, make_person, tmp_path, version):
    pid = make_person("Karl", "Berger", **OLD)
    upload(client, pid)
    crop = client.put(f"/api/persons/{pid}/photo/crop", json={"left": 50, "top": 40, "size": 200})
    assert crop.status_code == 200, crop.text
    response = client.get(
        f"/api/export/gedcom?version={version}&photos=true&anonymize_living=false"
    )
    archive = tmp_path / "export.bin"
    archive.write_bytes(response.content)

    target = tmp_path / "ziel"
    (target / "photos").mkdir(parents=True)
    url = f"sqlite:///{(target / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with Session(engine) as session, open_import_source(archive, folder=False) as (data, media):
        report = import_gedcom(session, read_gedcom(data), media=media, photo_dir=target / "photos")
        session.commit()
        (karl,) = [p for p in session.query(Person).all() if p.given_names == "Karl"]
        assert karl.photo_path is not None
        assert crop_of(karl) is not None and (crop_of(karl).left, crop_of(karl).size) == (50, 200)
    engine.dispose()
    assert report.photos == 1


# --- API: Speichern im Fenster ------------------------------------------------------------------


class FakeDialog:
    def __init__(self, target):
        self.target = target
        self.suggested: list[str] = []

    def __call__(self, suggested_name: str):
        self.suggested.append(suggested_name)
        return self.target


@pytest.fixture
def window_client(settings, tmp_path):
    (tmp_path / "ziel").mkdir()
    dialog = FakeDialog(tmp_path / "ziel" / "datei")
    app = create_app(settings, save_dialog=dialog)
    with api_client(app) as test_client:
        test_client.dialog = dialog
        yield test_client
    app.state.trees.close()


def test_save_gdz_in_window(window_client, make_person):
    pid = window_client.post(
        "/api/persons", json={"given_names": "Karl", "surname": "Berger", **OLD}
    ).json()["id"]
    upload(window_client, pid)
    response = window_client.post(
        "/api/files/save",
        json={"kind": "gedcom", "version": "7.0", "photos": True, "anonymize_living": False},
    )
    assert response.status_code == 200
    target = window_client.dialog.target
    assert response.json() == {"saved": target.name, "photos": 1}
    assert window_client.dialog.suggested == ["stammbaum.gdz"]
    with zipfile.ZipFile(target) as archive:
        assert "gedcom.ged" in archive.namelist()


def test_save_plain_7_in_window(window_client):
    response = window_client.post("/api/files/save", json={"kind": "gedcom", "version": "7.0"})
    assert response.json()["photos"] == 0
    assert window_client.dialog.suggested == ["stammbaum.ged"]
    content = window_client.dialog.target.read_bytes()
    assert b"2 VERS 7.0" in content and b"\r\n" not in content

"""Fotos beim GEDCOM-Import (Plan 14, Schritt 3): Hauptbild wählen, speichern, Rest notieren."""

import io
import zipfile

import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Person
from stammbaum.db.session import make_engine
from stammbaum.services import testfamily
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_media import UPLOADED, FolderMedia, ZipMedia
from stammbaum.services.gedcom_read import read_gedcom
from stammbaum.services.photos import Crop, crop_of, default_crop, photo_file


def ged(*lines: str) -> bytes:
    return ("\n".join(["0 HEAD", "1 CHAR UTF-8", *lines, "0 TRLR"]) + "\n").encode()


def image(fmt="JPEG", size=(400, 300)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "green").save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.fixture
def folder(tmp_path):
    """Ordner wie beim Export eines anderen Programms: familie.ged + fotos/."""
    base = tmp_path / "ahnen"
    (base / "fotos").mkdir(parents=True)
    (base / "fotos" / "karl.jpg").write_bytes(image())
    (base / "fotos" / "karl2.png").write_bytes(image("PNG"))
    (base / "fotos" / "kaputt.jpg").write_bytes(b"kein Bild")
    (base / "fotos" / "urkunde.pdf").write_bytes(b"%PDF")
    return base


def run(session, tree_paths, folder, *lines):
    """Import mit Fotos aus dem Ordner; liefert Bericht und Personen."""
    media = FolderMedia(folder / "familie.ged") if folder is not None else None
    report = import_gedcom(
        session, read_gedcom(ged(*lines)), media=media, photo_dir=tree_paths.photo_dir
    )
    session.commit()
    return report, list(session.scalars(select(Person).order_by(Person.id)))


KARL = ("0 @I1@ INDI", "1 NAME Karl /Berger/")


def test_first_image_becomes_photo(session, tree_paths, folder):
    report, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE", "2 FILE fotos/karl.jpg", "3 FORM jpg",
        "1 OBJE", "2 FILE fotos/karl2.png",
    )  # fmt: skip
    assert photo_file(p, tree_paths.photo_dir, "full").is_file()
    assert crop_of(p) == default_crop(400, 300)
    assert report.photos == 1
    # weitere Dateien gehen nicht verloren: Anmerkung (gezählt), nicht „nicht übernommen“
    assert p.notes == "Datei: fotos/karl2.png"
    assert report.in_notes["Datei"] == 1
    assert report.not_imported == []


def test_primary_mark_wins(session, tree_paths, folder):
    # _PRIM Y (Ancestry, MyHeritage, RootsMagic) am Verweis oder am Datensatz
    report, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE @O1@",
        "1 OBJE @O2@", "2 _PRIM Y",
        "0 @O1@ OBJE", "1 FILE fotos/karl.jpg",
        "0 @O2@ OBJE", "1 FILE fotos/karl2.png",
    )  # fmt: skip
    assert p.photo_path.endswith(".png")
    assert p.notes == "Datei: fotos/karl.jpg"

    _, (_, q) = run(
        session, tree_paths, folder, "0 @I2@ INDI", "1 NAME Lena /Berger/",
        "1 OBJE @O3@", "1 OBJE @O4@",
        "0 @O3@ OBJE", "1 FILE fotos/karl.jpg",
        "0 @O4@ OBJE", "1 FILE fotos/karl2.png", "1 _PRIM Y",
    )  # fmt: skip
    assert q.photo_path.endswith(".png")


def test_non_images_are_skipped_for_photo(session, tree_paths, folder):
    # PDF/TIFF/… kommen nicht als Foto in Frage – auch nicht, wenn sie zuerst stehen.
    report, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE", "2 FILE fotos/urkunde.pdf", "3 FORM pdf", "2 TITL Geburtsurkunde",
        "1 OBJE", "2 FILE fotos/scan", "3 FORM image/tiff",
        "1 OBJE", "2 FILE fotos/karl.jpg",
    )  # fmt: skip
    assert p.photo_path.endswith(".jpg")
    assert p.notes == "Datei: fotos/urkunde.pdf (Geburtsurkunde)\nDatei: fotos/scan"
    assert report.photos == 1


def test_form_decides_without_extension(session, tree_paths, folder):
    (folder / "fotos" / "bild").write_bytes(image())
    _, (p,) = run(
        session, tree_paths, folder, *KARL, "1 OBJE", "2 FILE fotos/bild", "3 FORM image/jpeg"
    )
    assert p.photo_path is not None


def test_crop_from_gedcom7(session, tree_paths, folder):
    _, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE @O1@", "2 CROP", "3 TOP 20", "3 LEFT 50", "3 HEIGHT 200", "3 WIDTH 100",
        "0 @O1@ OBJE", "1 FILE fotos/karl.jpg", "2 FORM image/jpeg",
    )  # fmt: skip
    assert crop_of(p) == Crop(left=50, top=70, size=100)


def test_failed_photo_is_reported_and_noted(session, tree_paths, folder):
    # Kein Ausweichen auf das nächste Bild – sonst landet still eine Urkunde als Porträt.
    report, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE", "2 FILE fotos/kaputt.jpg",
        "1 OBJE", "2 FILE fotos/karl.jpg",
    )  # fmt: skip
    assert p.photo_path is None
    assert report.photos == 0
    assert report.not_imported == [
        "Karl Berger: Foto „fotos/kaputt.jpg“ – kein gültiges Bild (JPEG, PNG oder WebP)"
    ]
    assert p.notes == ("Datei: fotos/kaputt.jpg (Foto nicht übernommen)\nDatei: fotos/karl.jpg")


def test_missing_and_outside_files(session, tree_paths, folder):
    report, _ = run(
        session, tree_paths, folder, *KARL, "1 OBJE", "2 FILE fotos/fehlt.jpg",
        "0 @I2@ INDI", "1 NAME Lena /Berger/", "1 OBJE", "2 FILE ../geheim.jpg",
    )  # fmt: skip
    assert report.not_imported == [
        "Karl Berger: Foto „fotos/fehlt.jpg“ – nicht gefunden",
        "Lena Berger: Foto „../geheim.jpg“ – liegt außerhalb des Ordners der GEDCOM-Datei",
    ]


def test_without_media_source(session, tree_paths):
    # Hochgeladene .ged: kein Ordner bekannt – Bericht erklärt, wie die Fotos mitkommen.
    report, (p,) = run(
        session, tree_paths, None, *KARL, "1 OBJE", "2 FILE fotos/karl.jpg",
    )  # fmt: skip
    assert p.photo_path is None
    assert report.not_imported == [f"Karl Berger: Foto „fotos/karl.jpg“ – {UPLOADED}"]


def test_several_files_in_one_record(session, tree_paths, folder):
    # 5.5.1 erlaubt mehrere FILE in einem OBJE-Datensatz – jede ist ein eigener Verweis.
    _, (p,) = run(
        session, tree_paths, folder, *KARL,
        "1 OBJE @O1@",
        "0 @O1@ OBJE", "1 FILE fotos/urkunde.pdf", "1 FILE fotos/karl.jpg",
    )  # fmt: skip
    assert p.photo_path.endswith(".jpg")
    assert p.notes == "Datei: fotos/urkunde.pdf"


def test_object_without_file(session, tree_paths, folder):
    # 5.5: eingebettete Daten (BLOB) statt Datei – bleibt als Hinweis stehen
    report, (p,) = run(session, tree_paths, folder, *KARL, "1 OBJE", "2 BLOB abc")
    assert p.notes == "Datei: (ohne Namen)"
    assert report.not_imported == []


def test_family_and_event_files_go_to_notes(session, tree_paths, folder):
    report, (karl, maria) = run(
        session, tree_paths, folder, *KARL,
        "1 BIRT", "2 DATE 1890", "2 OBJE", "3 FILE fotos/urkunde.pdf",
        "1 FAMS @F1@",
        "0 @I2@ INDI", "1 NAME Maria /Huber/", "1 FAMS @F1@",
        "0 @F1@ FAM", "1 HUSB @I1@", "1 WIFE @I2@", "1 OBJE", "2 FILE fotos/hochzeit.jpg",
    )  # fmt: skip
    assert "Geburt: Datei: fotos/urkunde.pdf" in karl.notes
    assert "Datei (mit Karl Berger): fotos/hochzeit.jpg" in maria.notes
    assert karl.photo_path is None and maria.photo_path is None  # nie als Personenfoto
    assert report.not_imported == []


# --- Rundreise mit Fotos -------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["5.5.1", "7.0"])
def test_round_trip_keeps_photos_and_crop(tmp_path, version):
    """Eigener Export + Fotoordner als ZIP → dieselben Fotos mit demselben Ausschnitt."""
    source = testfamily.build(tmp_path / "quelle")
    engine = make_engine(source.db_url)
    with Session(engine) as session:
        persons = list(session.scalars(select(Person).order_by(Person.id)))
        photos = {p.photo_path for p in persons if p.photo_path}
        text = export_gedcom(persons, list_families(session), version=version, photos=photos)
        expected = {
            (p.given_names, p.surname): (crop_of(p), photo_file(p, source.photo_dir, "full"))
            for p in persons
            if p.photo_path
        }
    engine.dispose()
    assert expected, "Die Testfamilie sollte Fotos haben"

    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("gedcom.ged", text.encode("utf-8"))
        for _, original in expected.values():
            zf.write(original, f"photos/{original.name}")

    target = tmp_path / "ziel"
    (target / "photos").mkdir(parents=True)
    url = f"sqlite:///{(target / 'ziel.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with Session(engine) as session, ZipMedia(archive) as media:
        report = import_gedcom(
            session, read_gedcom(media.gedcom), media=media, photo_dir=target / "photos"
        )
        session.commit()
        got = {
            (p.given_names, p.surname): crop_of(p)
            for p in session.scalars(select(Person))
            if p.photo_path
        }
    engine.dispose()
    assert got == {key: crop for key, (crop, _) in expected.items()}
    assert report.photos == len(expected)
    assert report.not_imported == [] and report.in_notes["Datei"] == 0


def test_gedcom7_file_names_are_shown_decoded(session, tree_paths, folder):
    # 7.0 schreibt FILE als URI („Bront%C3%AB“) – in Anmerkung und Bericht lesbar, also „Brontë“.
    # In 5.5 bleibt der Name, wie er dasteht (ein „%“ kann dort wörtlich gemeint sein).
    (folder / "fotos" / "Brontë.jpg").write_bytes(image())
    report, (p,) = run(
        session, tree_paths, folder, "1 GEDC", "2 VERS 7.0", *KARL,
        "1 OBJE", "2 FILE fotos/Bront%C3%AB.jpg", "3 FORM image/jpeg",
        "1 OBJE", "2 FILE fotos/Urkunde%20Karl.pdf", "3 FORM application/pdf",
    )  # fmt: skip
    assert p.photo_path is not None
    assert p.notes == "Datei: fotos/Urkunde Karl.pdf"

    _, (_, q) = run(
        session, tree_paths, folder, "0 @I2@ INDI", "1 NAME Lena /Berger/",
        "1 OBJE", "2 FILE fotos/100%25.pdf",
    )  # fmt: skip
    assert q.notes == "Datei: fotos/100%25.pdf"

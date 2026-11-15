"""Öffentliche GEDCOM-Prüfdateien (Plan 12, Schritt 7; Plan 13, Schritt 4).

Die Dateien liegen nur lokal (Lizenz unklar, `testdata/` ist gitignored) – fehlen sie, werden
diese Tests übersprungen. Quellen:
- testdata/gedcom/: github.com/findmypast/gedcom-samples (Torture Test, Queen.ged), GEDCOM 5.5
- testdata/gedcom70/: github.com/FamilySearch/GEDCOM.io, testfiles/gedcom70 (offizielle
  Testdateien zu GEDCOM 7.0)
Geprüft wird, was für jede Datei gelten muss: kein Absturz, jede Person und jede nicht leere
Familie kommt an; bei 7.0 zusätzlich keine 7.0-typischen Fehlmeldungen; bei GEDZIP (.gdz,
Plan 14) kommen die Fotos aus dem Archiv.
"""

import re

import pytest
from sqlalchemy.orm import Session

from stammbaum.config import PROJECT_ROOT
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.services.gedcom_import import ImportReport, import_gedcom
from stammbaum.services.gedcom_media import open_import_source
from stammbaum.services.gedcom_read import GedcomFile, read_gedcom

TESTDATA = PROJECT_ROOT / "testdata"


def _samples(folder: str) -> list:
    path = TESTDATA / folder
    return sorted(path.glob("*.ged")) if path.is_dir() else []


SAMPLES_55 = _samples("gedcom")
SAMPLES_70 = _samples("gedcom70")


def _import(path, tmp_path) -> tuple[GedcomFile, ImportReport]:
    file = read_gedcom(path.read_bytes())
    url = f"sqlite:///{(tmp_path / 'probe.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    try:
        with Session(engine) as session:
            report = import_gedcom(session, file)
            session.commit()
    finally:
        engine.dispose()
    return file, report


def _everything_arrived(file: GedcomFile, report: ImportReport) -> None:
    assert report.persons == len(file.records_of("INDI"))
    skipped = sum("ist leer" in problem for problem in report.problems)
    split = sum("erneute Heirat" in problem for problem in report.problems)
    assert report.families == len(file.records_of("FAM")) - skipped + split


@pytest.mark.skipif(not SAMPLES_55, reason="keine Prüfdateien in testdata/gedcom/")
@pytest.mark.parametrize("path", SAMPLES_55, ids=[p.name for p in SAMPLES_55])
def test_sample_imports_completely(path, tmp_path):
    file, report = _import(path, tmp_path)
    _everything_arrived(file, report)
    if path.name.startswith("TGC"):
        # Torture-Test: alle Varianten (nur CR oder CR+LF, ein oder zwei Namen) sind ANSEL
        assert report.encoding == "ANSEL"
        assert not any("Zeilen ohne GEDCOM-Aufbau" in problem for problem in report.problems)


@pytest.mark.skipif(not SAMPLES_70, reason="keine Prüfdateien in testdata/gedcom70/")
@pytest.mark.parametrize("path", SAMPLES_70, ids=[p.name for p in SAMPLES_70])
def test_gedcom7_sample_imports_completely(path, tmp_path):
    file, report = _import(path, tmp_path)
    _everything_arrived(file, report)
    assert file.is_v7
    assert report.encoding == "UTF-8"  # 7.0 kennt nur UTF-8
    # Die offiziellen Dateien sind fehlerfrei: keine Verweise ins Leere (auch kein @VOID@).
    # Erlaubt sind Hinweise: warnings70.ged hat absichtlich eine Familie ohne Partner und Kinder,
    # remarriage1.ged eine Wiederheirat in derselben Familie.
    notices = ("ist leer", "erneute Heirat")
    assert [p for p in report.problems if not any(n in p for n in notices)] == []
    # Jede Standard-Angabe hat eine deutsche Bezeichnung – kein rohes Kürzel in den Anmerkungen
    raw_tags = [label for label in report.in_notes if re.fullmatch(r"[A-Z]{3,5}", label)]
    assert raw_tags == []


# --- GEDZIP (Plan 14): offizielle .gdz von FamilySearch, ebenfalls nur lokal --------------------

GEDZIPS_70 = sorted((TESTDATA / "gedcom70").glob("*.gdz")) if SAMPLES_70 else []


@pytest.mark.skipif(not GEDZIPS_70, reason="keine GEDZIP-Dateien in testdata/gedcom70/")
@pytest.mark.parametrize("path", GEDZIPS_70, ids=[p.name for p in GEDZIPS_70])
def test_gedzip_sample_imports_with_photos(path, tmp_path):
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir()
    url = f"sqlite:///{(tmp_path / 'probe.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    try:
        with open_import_source(path, folder=False) as (data, media), Session(engine) as session:
            file = read_gedcom(data)
            report = import_gedcom(session, file, media=media, photo_dir=photo_dir)
            session.commit()
    finally:
        engine.dispose()
    _everything_arrived(file, report)
    assert file.is_v7
    assert report.not_imported == []  # jedes Hauptbild lag im Archiv und war ein gültiges Bild
    if path.name == "maximal70.gdz":
        # Ein Porträt (media/CharlotteBrontë.jpg, als URI kodiert) – die übrigen Medien (MP3,
        # Text, Adressen im Netz) stehen in den Anmerkungen.
        assert report.photos == 1
        assert len(list(photo_dir.glob("*.thumb.jpg"))) == 1

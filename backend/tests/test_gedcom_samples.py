"""Öffentliche GEDCOM-Prüfdateien (Plan 12, Schritt 7).

Die Dateien liegen nur lokal in testdata/gedcom/ (Lizenz unklar, gitignored) – fehlen sie, werden
diese Tests übersprungen. Quelle: github.com/findmypast/gedcom-samples (Torture Test, Queen.ged).
Geprüft wird nur, was für jede Datei gelten muss: kein Absturz, jede Person und jede nicht leere
Familie kommt an.
"""

import pytest
from sqlalchemy.orm import Session

from stammbaum.config import PROJECT_ROOT
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.services.gedcom_import import import_gedcom
from stammbaum.services.gedcom_read import read_gedcom

SAMPLE_DIR = PROJECT_ROOT / "testdata" / "gedcom"
SAMPLES = sorted(SAMPLE_DIR.glob("*.ged")) if SAMPLE_DIR.is_dir() else []


@pytest.mark.skipif(not SAMPLES, reason="keine Prüfdateien in testdata/gedcom/")
@pytest.mark.parametrize("path", SAMPLES, ids=[p.name for p in SAMPLES])
def test_sample_imports_completely(path, tmp_path):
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
    assert report.persons == len(file.records_of("INDI"))
    skipped = sum("ist leer" in problem for problem in report.problems)
    assert report.families == len(file.records_of("FAM")) - skipped
    if path.name.startswith("TGC"):
        # Torture-Test: alle Varianten (nur CR oder CR+LF, ein oder zwei Namen) sind ANSEL
        assert report.encoding == "ANSEL"
        assert not any("Zeilen ohne GEDCOM-Aufbau" in problem for problem in report.problems)

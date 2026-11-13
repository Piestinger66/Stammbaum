"""Testfamilie bauen (Plan 11): komplette Datenbank + Fotos in einem Arbeitsordner.

Übernommen wird sie erst danach (workspace.TreeManager.load_testfamily) – scheitert der Bau,
ist an keinem Baum etwas verändert.
"""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from stammbaum.config import PROJECT_ROOT, TreePaths
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.seed import load_seed

SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"


def build(work_dir: Path) -> TreePaths:
    """Legt work_dir an und baut darin Datenbank (aktuelles Schema) und Fotoordner."""
    work_dir.mkdir(parents=True)
    paths = TreePaths(work_dir)
    upgrade_to_head(paths.db_url)
    engine = make_engine(paths.db_url)
    try:
        with Session(engine) as session:
            data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
            load_seed(session, data, base_dir=SEED_FILE.parent, photo_dir=paths.photo_dir)
    finally:
        engine.dispose()  # Windows: Datei muss für das Verschieben/Kopieren frei sein
    paths.photo_dir.mkdir(exist_ok=True)  # auch ohne Fotos ein Ordner zum Tauschen
    return paths

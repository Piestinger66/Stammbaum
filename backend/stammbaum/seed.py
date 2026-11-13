"""Testdaten laden.

uv run python -m stammbaum.seed            # nur in leere Datenbank
uv run python -m stammbaum.seed --reset    # Datenbank sichern, löschen, neu befüllen
"""

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from stammbaum.config import PROJECT_ROOT, load_settings
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Person
from stammbaum.db.session import make_engine
from stammbaum.schemas import FamilyIn, PersonIn
from stammbaum.services.backup import create_backup
from stammbaum.services.families import create_family
from stammbaum.services.persons import create_person
from stammbaum.services.photos import Crop, save_photo, set_crop
from stammbaum.trees import current_tree_paths

DEFAULT_SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"


def load_seed(
    session: Session,
    data: dict[str, Any],
    base_dir: Path | None = None,
    photo_dir: Path | None = None,
) -> dict[str, int]:
    """Legt Personen und Familien an. Familien verweisen über "key" auf Personen.

    Fotos (Eintrag "photo": {"file": relativ zu base_dir, "crop": {left, top, size}}) werden
    nur eingetragen, wenn photo_dir angegeben ist. Gibt die Zuordnung key → Datenbank-ID zurück.
    """
    ids: dict[str, int] = {}
    for entry in data["persons"]:
        fields = {name: value for name, value in entry.items() if name not in ("key", "photo")}
        person = create_person(session, PersonIn.model_validate(fields))
        ids[entry["key"]] = person.id
        if photo_dir is not None and "photo" in entry:
            _add_photo(session, person, entry["photo"], base_dir or Path.cwd(), photo_dir)

    for entry in data["families"]:
        family = FamilyIn.model_validate(
            {
                "partner1_id": ids[entry["partner1"]] if "partner1" in entry else None,
                "partner2_id": ids[entry["partner2"]] if "partner2" in entry else None,
                "kind": entry.get("kind", "unknown"),
                "marriage_date": entry.get("marriage_date"),
                "marriage_place": entry.get("marriage_place"),
                "end_date": entry.get("end_date"),
                "children": [
                    {"child_id": ids[c["person"]], "relation": c.get("relation", "birth")}
                    for c in entry.get("children", [])
                ],
            }
        )
        create_family(session, family)
    return ids


def _add_photo(
    session: Session, person: Person, spec: dict[str, Any], base_dir: Path, photo_dir: Path
) -> None:
    """Foto über die normalen Foto-Funktionen eintragen (Prüfung, Vorschaubild, Ausschnitt)."""
    source = (base_dir / spec["file"]).resolve()
    # Nur Dateien aus dem Seed-Ordner – eine Testdatei darf nicht beliebige Pfade lesen.
    if base_dir.resolve() not in source.parents:
        raise ValueError(f"Foto liegt außerhalb des Seed-Ordners: {spec['file']}")
    save_photo(session, person, source.read_bytes(), photo_dir)
    if "crop" in spec:
        set_crop(session, person, Crop(**spec["crop"]), photo_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Testdaten in die Datenbank laden.")
    parser.add_argument("--file", type=Path, default=DEFAULT_SEED_FILE)
    parser.add_argument(
        "--reset", action="store_true", help="Datenbank vorher sichern und neu anlegen"
    )
    args = parser.parse_args(argv)

    # Arbeitet auf dem zuletzt geöffneten Stammbaum (Plan 10) – wie das Programm beim Start.
    settings = current_tree_paths(load_settings())
    print(f"Stammbaum: {settings.data_dir.name}")

    if args.reset and settings.db_path.exists():
        # Sicherheitsnetz: Vor dem Löschen immer eine Sicherung anlegen.
        engine = make_engine(settings.db_url)
        backup = create_backup(
            engine, settings.backup_dir, settings.photo_dir, reason="vor-zuruecksetzen"
        )
        engine.dispose()
        settings.db_path.unlink()
        # Fotos gehören zu den gelöschten Personen (Dateinamen enthalten deren IDs).
        if settings.photo_dir.is_dir():
            shutil.rmtree(settings.photo_dir)
        print(f"Sicherung angelegt: {backup}")

    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    try:
        with Session(engine) as session:
            if session.scalar(select(func.count()).select_from(Person)):
                print("Die Datenbank ist nicht leer. Mit --reset sichern und neu anlegen.")
                return 1
            data = json.loads(args.file.read_text(encoding="utf-8"))
            ids = load_seed(session, data, base_dir=args.file.parent, photo_dir=settings.photo_dir)
    finally:
        engine.dispose()

    print(f"{len(ids)} Personen geladen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

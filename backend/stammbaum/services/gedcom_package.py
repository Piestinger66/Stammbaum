"""GEDCOM-Export mit Fotos verpacken (Plan 16): ZIP (5.5.1) oder GEDZIP `.gdz` (7.0).

Aufbau beider Archive: die GEDCOM-Datei im Wurzelverzeichnis und die Fotos unter `photos/` –
genau die Pfade, auf die der Export verweist. GEDZIP verlangt den Namen `gedcom.ged`.

Sicherheit: Fotonamen stammen aus der Datenbank, die aus einer fremden Sicherung kommen kann.
Aufgenommen wird nur, was `photo_file` als gültigen Namen im Fotoordner anerkennt; die Namen im
Archiv vergeben wir selbst. So gelangt nie eine Datei von außerhalb des Fotoordners hinein.
"""

import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import Literal

from stammbaum.db.models import Citation, CitationImage, Person
from stammbaum.services.gedcom_export import PHOTO_DIR
from stammbaum.services.photos import photo_file
from stammbaum.services.scans import is_scan_name, scan_file

PackageKind = Literal["zip", "gdz"]
GEDCOM_IN_PACKAGE: dict[PackageKind, str] = {"zip": "stammbaum.ged", "gdz": "gedcom.ged"}


def _photo_path(name: str, photo_dir: Path) -> Path | None:
    """Pfad eines Fotos oder Scans (Plan 18) – nur bei gültigem Namensmuster."""
    if is_scan_name(name):
        return scan_file(CitationImage(file=name), photo_dir, "full")
    return photo_file(Person(photo_path=name), photo_dir, "full")


def available_photos(persons: Iterable[Person], photo_dir: Path) -> set[str]:
    """Fotodateien der Personen, die gültig benannt sind und wirklich im Fotoordner liegen."""
    found: set[str] = set()
    for person in persons:
        path = photo_file(person, photo_dir, "full")
        if path is not None and path.is_file() and person.photo_path is not None:
            found.add(person.photo_path)
    return found


def available_scans(citations: Iterable[Citation], photo_dir: Path) -> set[str]:
    """Scan-Dateien der Belege (Plan 18), die gültig benannt sind und wirklich vorliegen."""
    found: set[str] = set()
    for citation in citations:
        for image in citation.images:
            path = scan_file(image, photo_dir, "full")
            if path is not None and path.is_file():
                found.add(image.file)
    return found


def write_package(
    target: Path, text: str, photos: Iterable[str], photo_dir: Path, kind: PackageKind
) -> None:
    """Schreibt das Archiv nach `target`. Fotos unkomprimiert (JPEG/PNG/WebP sind es schon)."""
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            GEDCOM_IN_PACKAGE[kind], text.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED
        )
        for name in photos:
            path = _photo_path(name, photo_dir)
            if path is None or not path.is_file():
                continue  # ungültiger Name oder Datei inzwischen verschwunden
            archive.write(path, f"{PHOTO_DIR}/{path.name}", compress_type=zipfile.ZIP_STORED)

"""Scans zu Belegen (Plan 18): Kirchenbuchseite, Urkunde o. Ä. als Bild.

Ablage im Fotoordner wie die Hintergrundbilder – so kommen Scans ohne Sonderweg in jede
Sicherung: sc<Beleg>-<Token>.<ext> (Original in voller Auflösung, damit die Schrift lesbar
bleibt) und sc<Beleg>-<Token>.thumb.jpg (Vorschau, Seitenverhältnis bleibt).

Sicherheit wie beim Personenfoto (services/photos.py): Format am Inhalt erkannt, Größe und
Pixelzahl begrenzt, Metadaten entfernt (neu kodiert), Dateinamen nur nach festem Muster.
"""

import re
import secrets
from pathlib import Path

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Citation, CitationImage
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.services.photos import (
    MEDIA_TYPES,
    PhotoSize,
    _without_alpha,
    load_clean,
    write_image,
)

THUMB_SIDE = 320
MAX_SCANS = 50  # je Beleg – genug für mehrseitige Urkunden, begrenzt den Platz

# Nur selbst erzeugte Dateinamen werden je angefasst – schützt vor manipulierten DB-Werten.
NAME = re.compile(r"^sc(\d+)-([0-9a-f]{8})\.(jpg|png|webp)$")
FILE = re.compile(r"^sc\d+-[0-9a-f]{8}(?:\.thumb\.jpg|\.(?:jpg|png|webp))$")


def is_scan_name(name: str) -> bool:
    return bool(NAME.match(name))


def _thumb_name(name: str) -> str:
    return name.rsplit(".", 1)[0] + ".thumb.jpg"


def scan_file(image: CitationImage, photo_dir: Path, size: PhotoSize) -> Path | None:
    match = NAME.match(image.file or "")
    if not match:
        return None
    path = photo_dir / (image.file if size == "full" else _thumb_name(image.file))
    return path if path.resolve().parent == photo_dir.resolve() else None


def media_type(path: Path) -> str:
    key = "thumb.jpg" if path.name.endswith(".thumb.jpg") else path.suffix.lstrip(".")
    return MEDIA_TYPES[key]


def scan_urls(image: CitationImage) -> tuple[str, str]:
    """URL von Original und Vorschau; der Token im Namen wirkt gegen veraltete Cache-Bilder."""
    match = NAME.match(image.file or "")
    version = match.group(2) if match else "0"
    base = f"/api/scans/{image.id}?v={version}"
    return base, f"{base}&size=thumb"


def get_scan(session: Session, scan_id: int) -> CitationImage:
    image = session.get(CitationImage, scan_id)
    if image is None:
        raise NotFoundError("Scan", scan_id)
    return image


def store_scan(citation: Citation, data: bytes, photo_dir: Path) -> str:
    """Prüft und speichert einen Scan, hängt ihn an den Beleg (ohne commit). `citation` braucht
    schon eine Id. Liefert den Dateinamen."""
    if len(citation.images) >= MAX_SCANS:
        raise DomainError("too_many_scans", f"Ein Beleg kann höchstens {MAX_SCANS} Scans haben.")
    image, ext, icc_profile = load_clean(data)
    photo_dir.mkdir(parents=True, exist_ok=True)
    name = f"sc{citation.id}-{secrets.token_hex(4)}.{ext}"
    image = write_image(image, photo_dir / name, ext, icc_profile)
    thumb = _without_alpha(image)  # neue Kopie in RGB; Transparenz auf Weiß
    thumb.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.Resampling.LANCZOS)
    thumb.save(photo_dir / _thumb_name(name), "JPEG", quality=85)

    position = max((i.position for i in citation.images), default=0) + 1
    citation.images.append(CitationImage(file=name, position=position))
    return name


def add_scan(session: Session, citation: Citation, data: bytes, photo_dir: Path) -> None:
    name = store_scan(citation, data, photo_dir)
    try:
        session.commit()
    except BaseException:
        session.rollback()
        for path in (photo_dir / name, photo_dir / _thumb_name(name)):
            path.unlink(missing_ok=True)
        raise


def delete_scan(session: Session, citation: Citation, scan_id: int, photo_dir: Path) -> None:
    image = get_scan(session, scan_id)
    if image.citation_id != citation.id:
        raise NotFoundError("Scan", scan_id)
    citation.images.remove(image)
    session.commit()
    remove_orphan_scans(session, photo_dir)


def remove_orphan_scans(session: Session, photo_dir: Path | None) -> None:
    """Scan-Dateien ohne Beleg löschen – nach dem Löschen von Beleg, Person oder Familie.

    Läuft erst nach dem Commit: bei einem Datenbankfehler geht so kein Scan verloren. Über den
    Ordner statt über die gelöschten Datensätze, weil Belege per ON DELETE CASCADE in der
    Datenbank verschwinden (auch beim Aufräumen leerer Familien), ohne dass Python sie sieht.
    """
    if photo_dir is None or not photo_dir.is_dir():
        return
    known = set(session.scalars(select(CitationImage.file)))
    keep = known | {_thumb_name(name) for name in known}
    for path in photo_dir.iterdir():
        if FILE.match(path.name) and path.name not in keep:
            path.unlink(missing_ok=True)

"""Hintergrundbild je Ansicht (Plan 6, Schritt 5).

Die Datei liegt im Fotoordner (bg<Ansicht>-<zufällig>.<endung>) und kommt so automatisch in jede
Sicherung. Geprüft und bereinigt wird wie bei Personenfotos; sehr große Bilder werden verkleinert,
weil sie nur als Hintergrund dienen und sonst Anzeige und Bildexport bremsen.
"""

import re
import secrets
import shutil
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session

from stammbaum.db.models import View
from stammbaum.services.photos import load_clean, write_image

MAX_SIDE = 4096

# Nur selbst erzeugte Dateinamen werden je angefasst – schützt vor manipulierten DB-Werten.
_NAME = re.compile(r"^bg(\d+)-([0-9a-f]{8})\.(jpg|png|webp)$")


def background_file(view: View, photo_dir: Path) -> Path | None:
    name = view.background_path
    if not name or not _NAME.match(name):
        return None
    path = photo_dir / name
    return path if path.resolve().parent == photo_dir.resolve() else None


def _new_name(view: View, ext: str) -> str:
    return f"bg{view.id}-{secrets.token_hex(4)}.{ext}"


def _unlink(view: View, photo_dir: Path) -> None:
    path = background_file(view, photo_dir)
    if path is not None:
        path.unlink(missing_ok=True)


def save_background(session: Session, view: View, data: bytes, photo_dir: Path) -> None:
    """Prüft, verkleinert bei Bedarf und ersetzt ein vorhandenes Hintergrundbild."""
    image, ext, icc_profile = load_clean(data)
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)  # verkleinert nur
    photo_dir.mkdir(parents=True, exist_ok=True)
    name = _new_name(view, ext)
    write_image(image, photo_dir / name, ext, icc_profile)
    _unlink(view, photo_dir)  # altes Bild erst entfernen, wenn das neue gespeichert ist
    view.background_path = name
    session.commit()


def remove_background(session: Session, view: View, photo_dir: Path) -> None:
    _unlink(view, photo_dir)
    view.background_path = None
    session.commit()


def copy_background(session: Session, source: View, target: View, photo_dir: Path) -> None:
    """Beim Duplizieren: eigene Kopie der Datei, damit beide Ansichten unabhängig bleiben."""
    path = background_file(source, photo_dir)
    if path is None or not path.is_file():
        return
    name = _new_name(target, path.suffix.lstrip("."))
    shutil.copyfile(path, photo_dir / name)
    target.background_path = name
    session.commit()

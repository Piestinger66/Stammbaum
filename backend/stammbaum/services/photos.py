"""Fotos je Person: prüfen, speichern, Vorschaubild erzeugen, löschen.

Ablage im Datenordner: photos/<person_id>-<token>.<ext> (Original) und
photos/<person_id>-<token>.thumb.jpg (Vorschau). In der Datenbank steht nur der Dateiname
des Originals. Der zufällige Token wechselt bei jedem Upload – so zeigt der Browser nie
ein veraltetes Bild aus seinem Cache.

Sicherheit: Das Format wird am Inhalt erkannt (nicht am Dateinamen), Größe und Pixelzahl
sind begrenzt (Schutz vor "Dekompressionsbomben"), Metadaten wie GPS-Koordinaten werden
beim Speichern entfernt. Dafür wird das Bild neu kodiert (JPEG/WebP mit Qualität 95,
PNG verlustfrei) – die volle Auflösung bleibt erhalten.

Das Vorschaubild zeigt einen quadratischen Ausschnitt (in der DB gespeichert, im Formular
wählbar). Jede Änderung vergibt einen neuen Token.
"""

import io
import re
import secrets
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from stammbaum.db.models import Person
from stammbaum.errors import DomainError

MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 50_000_000
THUMB_SIZE = 160
MIN_CROP = 32  # kleinerer Ausschnitt ergäbe nur noch Pixelbrei


@dataclass(frozen=True)
class Crop:
    """Quadratischer Ausschnitt fürs Vorschaubild, in Pixeln des gespeicherten Originals."""

    left: int
    top: int
    size: int


def default_crop(width: int, height: int) -> Crop:
    """Startausschnitt: 2/3 der kürzeren Seite, waagerecht mittig, oben mit 10 % Abstand.

    Bei Porträts sitzt das Gesicht meist im oberen Drittel – die Bildmitte träfe oft den
    Oberkörper. Wer es anders braucht, wählt den Ausschnitt im Formular.
    """
    size = round(min(width, height) * 2 / 3)
    return Crop(left=(width - size) // 2, top=min(round(height * 0.1), height - size), size=size)


def crop_fits(crop: Crop, width: int, height: int) -> bool:
    """Liegt der Ausschnitt ganz im Bild und ist groß genug?"""
    return (
        crop.size >= MIN_CROP
        and crop.left >= 0
        and crop.top >= 0
        and crop.left + crop.size <= width
        and crop.top + crop.size <= height
    )


def crop_of(person: Person) -> Crop | None:
    if None in (person.photo_crop_left, person.photo_crop_top, person.photo_crop_size):
        return None
    return Crop(person.photo_crop_left, person.photo_crop_top, person.photo_crop_size)


def _set_crop_fields(person: Person, crop: Crop | None) -> None:
    person.photo_crop_left = crop.left if crop else None
    person.photo_crop_top = crop.top if crop else None
    person.photo_crop_size = crop.size if crop else None


# Pillow-Formatname → (Dateiendung, Medientyp)
FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}
MEDIA_TYPES = {ext: media for ext, media in FORMATS.values()} | {"thumb.jpg": "image/jpeg"}

# Nur selbst erzeugte Dateinamen werden je angefasst – schützt vor manipulierten DB-Werten.
_NAME = re.compile(r"^(\d+)-([0-9a-f]{8})\.(jpg|png|webp)$")

PhotoSize = Literal["full", "thumb"]


def too_large_error() -> DomainError:
    return DomainError(
        "image_too_large",
        f"Das Bild ist zu groß (höchstens {MAX_BYTES // (1024 * 1024)} MB "
        f"und {MAX_PIXELS // 1_000_000} Megapixel).",
    )


def _invalid() -> DomainError:
    return DomainError("invalid_image", "Die Datei ist kein gültiges Bild (JPEG, PNG oder WebP).")


def _open(data: bytes) -> Image.Image:
    """Öffnet und dekodiert das Bild vollständig – oder wirft einen DomainError."""
    if len(data) > MAX_BYTES:
        raise too_large_error()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data))
            if image.format not in FORMATS:
                raise _invalid()
            # Vor dem Dekodieren prüfen: Image.open liest nur den Kopf der Datei.
            if image.width * image.height > MAX_PIXELS:
                raise too_large_error()
            image.load()
    except DomainError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise too_large_error() from exc
    except (OSError, SyntaxError, ValueError) as exc:
        raise _invalid() from exc
    return image


def _without_alpha(image: Image.Image) -> Image.Image:
    """Transparente Bereiche auf Weiß legen (JPEG kennt keine Transparenz)."""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, "white")
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return image.convert("RGB")


def _thumb_name(name: str) -> str:
    return name.rsplit(".", 1)[0] + ".thumb.jpg"


def is_valid_photo_name(name: str | None) -> bool:
    return bool(name and _NAME.match(name))


def photo_file(person: Person, photo_dir: Path, size: PhotoSize) -> Path | None:
    """Pfad zur Fotodatei – None, wenn kein (gültiger) Eintrag vorhanden ist."""
    name = person.photo_path
    if not is_valid_photo_name(name):
        return None
    path = photo_dir / (name if size == "full" else _thumb_name(name))
    # Doppelte Absicherung zusätzlich zum Namensmuster.
    if path.resolve().parent != photo_dir.resolve():
        return None
    return path


def media_type(path: Path) -> str:
    key = "thumb.jpg" if path.name.endswith(".thumb.jpg") else path.suffix.lstrip(".")
    return MEDIA_TYPES[key]


def photo_url(person: Person) -> str | None:
    match = _NAME.match(person.photo_path or "")
    return f"/api/persons/{person.id}/photo?v={match.group(2)}" if match else None


def remove_photo_files(person: Person, photo_dir: Path) -> None:
    for size in ("full", "thumb"):
        path = photo_file(person, photo_dir, size)
        if path is not None:
            path.unlink(missing_ok=True)


def save_photo(session: Session, person: Person, data: bytes, photo_dir: Path) -> None:
    """Prüft das Bild, speichert Original + Vorschau und ersetzt ein vorhandenes Foto."""
    store_photo(person, data, photo_dir)
    session.commit()


def store_photo(
    person: Person,
    data: bytes,
    photo_dir: Path,
    crop: Callable[[int, int], Crop] = default_crop,
) -> None:
    """Wie save_photo, aber ohne commit – für den GEDCOM-Import, der viele Fotos in einem Zug
    speichert (Plan 14). `person` braucht schon eine Id (flush). `crop` bekommt Breite und
    Höhe des gespeicherten Bildes und liefert den Ausschnitt fürs Vorschaubild."""
    image, ext, icc_profile = load_clean(data)
    photo_dir.mkdir(parents=True, exist_ok=True)
    name = f"{person.id}-{secrets.token_hex(4)}.{ext}"
    image = write_image(image, photo_dir / name, ext, icc_profile)

    chosen = crop(*image.size)
    _write_thumb(image, chosen, photo_dir / _thumb_name(name))

    # Altes Foto erst entfernen, wenn das neue sicher gespeichert ist.
    remove_photo_files(person, photo_dir)
    person.photo_path = name
    _set_crop_fields(person, chosen)


def crop_from_gedcom(
    image_width: int,
    image_height: int,
    *,
    top: int | None,
    left: int | None,
    height: int | None,
    width: int | None,
) -> Crop:
    """Ausschnitt aus GEDCOM-7.0-CROP (Pixel; TOP/LEFT = Versatz, HEIGHT/WIDTH = Größe).

    Fehlende Werte heißen laut Standard „ab 0“ bzw. „bis zum Bildrand“. Das Rechteck wird am
    Bild abgeschnitten; daraus das größte Quadrat, mittig im Rechteck – der Ersteller hat das
    Rechteck meist ums Gesicht gelegt. Unbrauchbare Angaben (negativ, außerhalb, kleiner als
    MIN_CROP) → Standardausschnitt statt Fehler: ein Foto soll am Ausschnitt nie scheitern.
    """
    top = 0 if top is None else top
    left = 0 if left is None else left
    if (
        top < 0
        or left < 0
        or (height is not None and height < 0)
        or (width is not None and width < 0)
    ):
        return default_crop(image_width, image_height)
    right = image_width if width is None else min(left + width, image_width)
    bottom = image_height if height is None else min(top + height, image_height)
    size = min(right - left, bottom - top)
    if size < MIN_CROP:
        return default_crop(image_width, image_height)
    return Crop(
        left=left + (right - left - size) // 2,
        top=top + (bottom - top - size) // 2,
        size=size,
    )


def load_clean(data: bytes) -> tuple[Image.Image, str, bytes | None]:
    """Prüft und öffnet ein hochgeladenes Bild: richtig gedreht, ohne Metadaten.

    Liefert Bild, Dateiendung und Farbprofil (das bleibt – es enthält keine Privatdaten).
    """
    image = _open(data)
    ext, _ = FORMATS[image.format]
    icc_profile = image.info.get("icc_profile")
    image = ImageOps.exif_transpose(image)  # Handyfotos richtig herum drehen
    image.info = {}  # alle übrigen Metadaten (EXIF, XMP, Kommentare) verwerfen
    return image, ext, icc_profile


def write_image(image: Image.Image, path: Path, ext: str, icc_profile: bytes | None) -> Image.Image:
    """Speichert im Originalformat; liefert das (für JPEG ggf. umgewandelte) Bild zurück."""
    options: dict = {"icc_profile": icc_profile} if icc_profile else {}
    if ext == "jpg":
        if image.mode not in ("RGB", "L", "CMYK"):
            image = _without_alpha(image)
        image.save(path, "JPEG", quality=95, **options)
    elif ext == "png":
        image.save(path, "PNG", optimize=True, **options)
    else:
        image.save(path, "WEBP", quality=95, **options)
    return image


def _write_thumb(image: Image.Image, crop: Crop, path: Path) -> None:
    box = (crop.left, crop.top, crop.left + crop.size, crop.top + crop.size)
    thumb = _without_alpha(image.crop(box)).resize(
        (THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS
    )
    thumb.save(path, "JPEG", quality=85)


def set_crop(session: Session, person: Person, crop: Crop, photo_dir: Path) -> None:
    """Neuen Ausschnitt übernehmen: Vorschaubild neu erzeugen, Dateien mit neuem Token."""
    original = photo_file(person, photo_dir, "full")
    if original is None or not original.is_file():
        raise DomainError("no_photo", "Für diese Person ist kein Foto gespeichert.")
    with Image.open(original) as image:
        width, height = image.size
        if not crop_fits(crop, width, height):
            raise DomainError(
                "invalid_crop",
                f"Der Ausschnitt muss im Bild ({width} × {height} px) liegen und mindestens "
                f"{MIN_CROP} px groß sein.",
            )
        name = f"{person.id}-{secrets.token_hex(4)}.{original.suffix.lstrip('.')}"
        _write_thumb(image, crop, photo_dir / _thumb_name(name))

    # Original nur umbenennen (nicht neu kodieren) – der neue Token sorgt dafür, dass der
    # Browser das neue Vorschaubild lädt statt das alte aus dem Cache.
    old_thumb = photo_file(person, photo_dir, "thumb")
    original.rename(photo_dir / name)
    if old_thumb is not None:
        old_thumb.unlink(missing_ok=True)
    person.photo_path = name
    _set_crop_fields(person, crop)
    session.commit()


def delete_photo(session: Session, person: Person, photo_dir: Path) -> None:
    remove_photo_files(person, photo_dir)
    person.photo_path = None
    _set_crop_fields(person, None)
    session.commit()

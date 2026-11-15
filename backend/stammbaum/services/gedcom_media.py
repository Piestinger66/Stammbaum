"""Woher der GEDCOM-Import Fotos liest (Plan 14).

In einer GEDCOM-Datei stehen nur Verweise auf Dateien (`1 OBJE` / `2 FILE fotos/opa.jpg`). Je nach
Herkunft der Datei kommen die Bytes aus:

- `ZipMedia`  – einem Archiv: GEDZIP (`.gdz`, GEDCOM 7.0) oder ein normales `.zip` mit einer
  `.ged` und den Bildern. Verweise gelten relativ zum Ordner der `.ged` im Archiv.
- `FolderMedia` – dem Ordner neben einer losen `.ged`, die im Programmfenster über den Dialog
  gewählt wurde (nur dann kennt der Server ihren Ort).
- `NoMedia` – nirgends: Die `.ged` wurde ohne ihren Ordner hochgeladen.

Sicherheit: Aus dem Archiv wird nichts entpackt; Einträge werden nur per Namen gelesen, und
zwar gedeckelt (Schutz vor „Zip-Bomben“). Im Ordner zählt nur, was nach dem Auflösen von `..`
und Verknüpfungen noch im Ordner der `.ged` liegt. Adressen im Netz werden nie geladen. Was
hier zurückkommt, sind rohe Bytes – geprüft und neu kodiert werden sie in services/photos.py.

Kein Foto bricht den Import ab: `read` meldet Probleme als `MediaUnavailable` mit einem Grund
für Anmerkung und Bericht. Fehler am Archiv selbst (kaputt, keine `.ged`) sind `DomainError`.
"""

import os
import posixpath
import re
import zipfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from stammbaum.errors import DomainError
from stammbaum.services.photos import MAX_BYTES as MAX_PHOTO_BYTES

MAX_MEDIA_BYTES = MAX_PHOTO_BYTES  # größer nimmt die Fotoprüfung ohnehin nicht an
MAX_GEDCOM_BYTES = 100 * 1024**2  # eine GEDCOM-Datei mit Millionen Personen ist kleiner
MAX_ZIP_ENTRIES = 10_000
GEDZIP_ENTRY = "gedcom.ged"  # GEDZIP-Regel: die GEDCOM-Datei heißt so und liegt ganz oben

ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06")  # erster Eintrag bzw. leeres Archiv

# Ein Schema hat mindestens zwei Zeichen – „C:“ ist ein Laufwerksbuchstabe, kein Schema.
_SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]+):")
_DRIVE = re.compile(r"^[A-Za-z]:")

NOT_FOUND = "nicht gefunden"
WEB = "Adresse im Netz – wird nicht geladen"
OUTSIDE = "liegt außerhalb des Ordners der GEDCOM-Datei"
UPLOADED = (
    "nicht übernommen – die GEDCOM-Datei wurde ohne ihren Ordner hochgeladen (Fotos kommen mit, "
    "wenn sie im Programmfenster über „Datei wählen“ oder als ZIP/GEDZIP geöffnet wird)"
)


def _too_large() -> str:
    return f"zu groß (höchstens {MAX_MEDIA_BYTES // 1024**2} MB)"


class MediaUnavailable(Exception):
    """Ein einzelner Verweis lässt sich nicht lesen; `reason` kommt in Anmerkung und Bericht."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class MediaSource:
    """Gemeinsame Schnittstelle: `read(ref)` liefert die Bytes oder wirft MediaUnavailable."""

    def read(self, ref: str) -> bytes:
        raise NotImplementedError

    def close(self) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        self.close()


def _candidates(ref: str) -> list[str]:
    """Verweis wie geschrieben und mit %xx dekodiert. 7.0 schreibt `FILE` als URI („mein%20bild“),
    5.5 als Pfad, in dem ein „%“ wörtlich gemeint sein kann – daher beide Lesarten."""
    ref = ref.strip()
    decoded = unquote(ref)
    return [ref] if decoded == ref else [ref, decoded]


def _web_or_file(ref: str) -> str | None:
    """Prüft das Schema: Netzadressen → MediaUnavailable, `file:`-URI → lokaler Pfad, sonst None."""
    match = _SCHEME.match(ref.strip())
    if match is None:
        return None
    if match.group(1).lower() != "file":
        raise MediaUnavailable(WEB)
    return url2pathname(urlparse(ref.strip()).path)


def _read_capped(stream, limit: int) -> bytes | None:
    """Liest höchstens limit Bytes; None, wenn es mehr wären – egal, was ein Dateikopf behauptet."""
    data = stream.read(limit + 1)
    return None if len(data) > limit else data


# --- Archiv ---------------------------------------------------------------------------------------


def _is_noise(name: str) -> bool:
    """Ordner und Begleitdateien, die macOS beim Packen einfügt („__MACOSX/“, „._name“)."""
    parts = PurePosixPath(name).parts
    return name.endswith("/") or "__MACOSX" in parts or parts[-1].startswith("._")


class ZipMedia(MediaSource):
    """GEDZIP oder ZIP. Öffnet das Archiv, wählt die GEDCOM-Datei und liest sie (`gedcom`)."""

    def __init__(self, path: Path) -> None:
        try:
            self._archive = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise DomainError(
                "gedcom_zip_invalid", "Die ZIP-Datei ist beschädigt oder kein ZIP-Archiv."
            ) from exc
        try:
            infos = self._archive.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise DomainError(
                    "gedcom_zip_too_many_entries",
                    f"Das Archiv enthält mehr als {MAX_ZIP_ENTRIES} Dateien.",
                )
            files = [info for info in infos if not _is_noise(info.filename)]
            self._by_name = {info.filename: info for info in files}
            # Windows unterscheidet Groß-/Kleinschreibung nicht – Verweise aus Windows-Programmen
            # passen deshalb oft nur so. Bei Doppelungen gewinnt der erste Eintrag.
            self._by_folded: dict[str, zipfile.ZipInfo] = {}
            for info in files:
                self._by_folded.setdefault(info.filename.casefold(), info)
            ged = self._choose_gedcom(files)
            self._base = posixpath.dirname(ged.filename)
            self.gedcom = self._read_gedcom(ged)
        except BaseException:
            self._archive.close()
            raise

    @staticmethod
    def _choose_gedcom(files: list[zipfile.ZipInfo]) -> zipfile.ZipInfo:
        for info in files:
            if info.filename == GEDZIP_ENTRY:
                return info
        candidates = [info for info in files if info.filename.casefold().endswith(".ged")]
        if not candidates:
            raise DomainError("gedcom_zip_no_ged", "Das Archiv enthält keine GEDCOM-Datei (.ged).")
        if len(candidates) > 1:
            names = ", ".join(info.filename for info in candidates[:5])
            raise DomainError(
                "gedcom_zip_many_ged",
                f"Das Archiv enthält mehrere GEDCOM-Dateien ({names}) – bitte nur eine einpacken.",
            )
        return candidates[0]

    def _read_gedcom(self, info: zipfile.ZipInfo) -> bytes:
        try:
            with self._archive.open(info) as stream:
                data = _read_capped(stream, MAX_GEDCOM_BYTES)
        except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, OSError) as exc:
            raise DomainError(
                "gedcom_zip_invalid", "Die GEDCOM-Datei im Archiv lässt sich nicht lesen."
            ) from exc
        if data is None:
            raise DomainError(
                "gedcom_too_large",
                f"Die GEDCOM-Datei ist zu groß (höchstens {MAX_GEDCOM_BYTES // 1024**2} MB).",
            )
        return data

    def _lookup(self, ref: str) -> zipfile.ZipInfo | None:
        for candidate in _candidates(ref):
            path = candidate.replace("\\", "/")
            if path.startswith("/") or _DRIVE.match(path):
                continue  # absoluter Pfad vom Rechner des Erstellers – nicht im Archiv
            name = posixpath.normpath(posixpath.join(self._base, path))
            if name == ".." or name.startswith("../"):
                continue
            info = self._by_name.get(name) or self._by_folded.get(name.casefold())
            if info is not None:
                return info
        return None

    def read(self, ref: str) -> bytes:
        if _web_or_file(ref) is not None:
            raise MediaUnavailable(NOT_FOUND)  # Pfad auf dem Rechner des Erstellers
        info = self._lookup(ref)
        if info is None:
            raise MediaUnavailable(NOT_FOUND)
        if info.flag_bits & 0x1:
            raise MediaUnavailable("im Archiv verschlüsselt")
        try:
            with self._archive.open(info) as stream:
                data = _read_capped(stream, MAX_MEDIA_BYTES)
        except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, OSError) as exc:
            raise MediaUnavailable("im Archiv beschädigt") from exc
        if data is None:
            raise MediaUnavailable(_too_large())
        return data

    def close(self) -> None:
        self._archive.close()


# --- Ordner neben der .ged ------------------------------------------------------------------------


class FolderMedia(MediaSource):
    """Verweise relativ zum Ordner der `.ged`; absolute Pfade nur, wenn sie darin liegen."""

    def __init__(self, ged_path: Path) -> None:
        self._base = ged_path.resolve().parent

    def read(self, ref: str) -> bytes:
        local = _web_or_file(ref)
        candidates = [local] if local is not None else _candidates(ref)
        outside = False
        for candidate in candidates:
            # Erst rein am Text prüfen (normpath löst „..“ ohne Dateisystem auf): Netzwerkpfade
            # (\\server\…) und alles außerhalb des Ordners dürfen das Dateisystem nie erreichen –
            # schon ein Zugriff auf \\server\… schickt unter Windows ggf. den Anmelde-Hash (NTLM)
            # an diesen Server. Danach resolve() für Verknüpfungen und ein zweites Mal prüfen.
            lexical = Path(os.path.normpath(self._base / candidate.replace("\\", "/")))
            if not lexical.is_relative_to(self._base):
                outside = True
                continue
            path = lexical.resolve()
            if not path.is_relative_to(self._base):
                outside = True
                continue
            if path.is_file():
                with open(path, "rb") as stream:
                    data = _read_capped(stream, MAX_MEDIA_BYTES)
                if data is None:
                    raise MediaUnavailable(_too_large())
                return data
        raise MediaUnavailable(OUTSIDE if outside else NOT_FOUND)


class NoMedia(MediaSource):
    """Hochgeladene `.ged`: Ihr Ordner ist unbekannt."""

    def read(self, ref: str) -> bytes:
        _web_or_file(ref)  # Netzadressen bekommen ihren eigenen Grund
        raise MediaUnavailable(UPLOADED)


# --- Quelle öffnen --------------------------------------------------------------------------------


@contextmanager
def open_import_source(path: Path, *, folder: bool) -> Iterator[tuple[bytes, MediaSource]]:
    """(GEDCOM-Bytes, Medienquelle) für eine Datei. ZIP wird am Inhalt erkannt, nicht an der
    Endung. `folder`: Liegt die `.ged` an ihrem echten Ort (Dialog), oder ist sie hochgeladen?"""
    with open(path, "rb") as stream:
        head = stream.read(4)
    if head in ZIP_MAGIC:
        media: MediaSource = ZipMedia(path)
        data = media.gedcom
    else:
        data = path.read_bytes()
        media = FolderMedia(path) if folder else NoMedia()
    with media:
        yield data, media

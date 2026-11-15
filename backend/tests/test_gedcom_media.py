"""Medienquellen für den GEDCOM-Import (Plan 14): Fotos aus ZIP/GEDZIP oder dem Ordner der .ged."""

import os
import zipfile

import pytest

from stammbaum.errors import DomainError
from stammbaum.services import gedcom_media
from stammbaum.services.gedcom_media import (
    FolderMedia,
    MediaUnavailable,
    NoMedia,
    ZipMedia,
    open_import_source,
)

GED = b"0 HEAD\n1 GEDC\n2 VERS 7.0\n0 TRLR\n"


def make_zip(path, entries, *, encrypted=()):
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    if encrypted:
        # zipfile kann nicht verschlüsseln. zipfile liest die Flags aus dem Zentralverzeichnis –
        # dort das Bit „verschlüsselt“ setzen reicht, um die Erkennung zu prüfen.
        raw = bytearray(path.read_bytes())
        pos = raw.find(b"PK\x01\x02")
        while pos != -1:
            name_len = int.from_bytes(raw[pos + 28 : pos + 30], "little")
            if raw[pos + 46 : pos + 46 + name_len].decode() in encrypted:
                raw[pos + 8] |= 0x1
            pos = raw.find(b"PK\x01\x02", pos + 46)
        path.write_bytes(bytes(raw))
    return path


def reason(source, ref):
    with pytest.raises(MediaUnavailable) as info:
        source.read(ref)
    return info.value.reason


# --- ZIP / GEDZIP ---------------------------------------------------------------------------


def test_gedzip_uses_gedcom_ged_at_root(tmp_path):
    path = make_zip(
        tmp_path / "a.gdz",
        {"gedcom.ged": GED, "andere.ged": b"x", "fotos/opa.jpg": b"bild"},
    )
    with ZipMedia(path) as media:
        assert media.gedcom == GED
        assert media.read("fotos/opa.jpg") == b"bild"


def test_zip_with_single_ged_in_subfolder(tmp_path):
    path = make_zip(
        tmp_path / "a.zip",
        {"export/familie.GED": GED, "export/bilder/oma.png": b"png", "export/x.txt": b""},
    )
    with ZipMedia(path) as media:
        assert media.gedcom == GED
        # Verweise gelten relativ zum Ordner der .ged im Archiv
        assert media.read("bilder/oma.png") == b"png"


def test_zip_ignores_macos_resource_files(tmp_path):
    path = make_zip(
        tmp_path / "a.zip",
        {"familie.ged": GED, "__MACOSX/._familie.ged": b"mac", "._familie.ged": b"mac"},
    )
    with ZipMedia(path) as media:
        assert media.gedcom == GED


@pytest.mark.parametrize(
    "entries, code",
    [
        ({"bild.jpg": b""}, "gedcom_zip_no_ged"),
        ({"a.ged": GED, "b/c.ged": GED}, "gedcom_zip_many_ged"),
    ],
)
def test_zip_without_clear_ged(tmp_path, entries, code):
    path = make_zip(tmp_path / "a.zip", entries)
    with pytest.raises(DomainError) as info:
        ZipMedia(path)
    assert info.value.code == code


def test_broken_zip(tmp_path):
    path = tmp_path / "a.zip"
    path.write_bytes(b"PK\x03\x04kaputt")
    with pytest.raises(DomainError) as info:
        ZipMedia(path)
    assert info.value.code == "gedcom_zip_invalid"


def test_zip_with_too_many_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(gedcom_media, "MAX_ZIP_ENTRIES", 3)
    path = make_zip(tmp_path / "a.zip", {"a.ged": GED, **{f"{i}.jpg": b"" for i in range(3)}})
    with pytest.raises(DomainError) as info:
        ZipMedia(path)
    assert info.value.code == "gedcom_zip_too_many_entries"


def test_zip_ged_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(gedcom_media, "MAX_GEDCOM_BYTES", 10)
    path = make_zip(tmp_path / "a.zip", {"a.ged": GED})
    with pytest.raises(DomainError) as info:
        ZipMedia(path)
    assert info.value.code == "gedcom_too_large"


@pytest.mark.parametrize(
    "ref, found",
    [
        ("fotos/opa.jpg", True),
        ("fotos\\opa.jpg", True),  # Windows-Programme schreiben Backslashes
        ("./fotos/opa.jpg", True),
        ("fotos/Opa.JPG", True),  # Groß-/Kleinschreibung: Windows unterscheidet nicht
        ("fotos/mein%20bild.jpg", True),  # 7.0: FILE ist eine URI
        ("fotos/mein bild.jpg", True),
        ("fotos/100%.jpg", True),  # 5.5: wörtliches Prozentzeichen
        ("../geheim.txt", False),
        ("/fotos/opa.jpg", False),
        ("C:\\Ahnen\\fotos\\opa.jpg", False),
        ("file:///C:/Ahnen/fotos/opa.jpg", False),
        ("fotos/fehlt.jpg", False),
        ("fotos", False),  # Ordner, keine Datei
    ],
)
def test_zip_reference_resolution(tmp_path, ref, found):
    path = make_zip(
        tmp_path / "a.zip",
        {
            "gedcom.ged": GED,
            "fotos/opa.jpg": b"opa",
            "fotos/mein bild.jpg": b"bild",
            "fotos/100%.jpg": b"prozent",
            "fotos/": b"",
        },
    )
    with ZipMedia(path) as media:
        if found:
            assert media.read(ref)
        else:
            assert reason(media, ref)


def test_zip_never_loads_web_addresses(tmp_path):
    path = make_zip(tmp_path / "a.zip", {"gedcom.ged": GED})
    with ZipMedia(path) as media:
        assert "Netz" in reason(media, "https://example.org/opa.jpg")


def test_zip_entry_read_is_capped(tmp_path, monkeypatch):
    # Gedeckelt gelesen – auch wenn der Kopf eine kleinere Größe behaupten würde.
    monkeypatch.setattr(gedcom_media, "MAX_MEDIA_BYTES", 10)
    path = make_zip(tmp_path / "a.zip", {"gedcom.ged": GED, "gross.jpg": b"x" * 11})
    with ZipMedia(path) as media:
        assert "groß" in reason(media, "gross.jpg")


def test_zip_encrypted_entry(tmp_path):
    path = make_zip(
        tmp_path / "a.zip", {"gedcom.ged": GED, "geheim.jpg": b"x"}, encrypted=["geheim.jpg"]
    )
    with ZipMedia(path) as media:
        assert "verschlüsselt" in reason(media, "geheim.jpg")


# --- Ordner neben einer losen .ged ------------------------------------------------------------


@pytest.fixture
def folder(tmp_path):
    base = tmp_path / "ahnen"
    (base / "fotos").mkdir(parents=True)
    (base / "fotos" / "opa.jpg").write_bytes(b"opa")
    (base / "fotos" / "mein bild.jpg").write_bytes(b"bild")
    (base / "familie.ged").write_bytes(GED)
    (tmp_path / "geheim.txt").write_bytes(b"geheim")
    return base


@pytest.mark.parametrize(
    "ref",
    [
        "fotos/opa.jpg",
        "fotos\\opa.jpg",
        "./fotos/opa.jpg",
        "fotos/mein%20bild.jpg",
    ],
)
def test_folder_relative_references(folder, ref):
    assert FolderMedia(folder / "familie.ged").read(ref)


def test_folder_absolute_reference_inside(folder):
    media = FolderMedia(folder / "familie.ged")
    absolute = str(folder / "fotos" / "opa.jpg")
    assert media.read(absolute) == b"opa"
    assert media.read((folder / "fotos" / "opa.jpg").as_uri()) == b"opa"


@pytest.mark.parametrize(
    "ref", ["../geheim.txt", "fotos/../../geheim.txt"], ids=["oben", "versteckt"]
)
def test_folder_rejects_paths_outside(folder, ref):
    assert "außerhalb" in reason(FolderMedia(folder / "familie.ged"), ref)


def test_folder_rejects_absolute_path_outside(folder):
    outside = str(folder.parent / "geheim.txt")
    assert "außerhalb" in reason(FolderMedia(folder / "familie.ged"), outside)


@pytest.mark.parametrize(
    "ref",
    [
        "\\\\angreifer\\freigabe\\opa.jpg",
        "//angreifer/freigabe/opa.jpg",
        "file://angreifer/freigabe/opa.jpg",
        "file:////angreifer/freigabe/opa.jpg",
        "D:opa.jpg",  # Laufwerk ohne Wurzel = Arbeitsordner des Laufwerks
    ],
)
def test_folder_never_touches_paths_outside(folder, ref, monkeypatch):
    # Netzwerkpfade (UNC) dürfen das Dateisystem gar nicht erst erreichen: Schon ein resolve()
    # oder is_file() auf \\server\… öffnet unter Windows eine Verbindung und kann den
    # Anmelde-Hash (NTLM) an einen fremden Server schicken.
    touched = []
    original_resolve = gedcom_media.Path.resolve

    def spy(self, *args, **kwargs):
        touched.append(str(self))
        return original_resolve(self, *args, **kwargs)

    media = FolderMedia(folder / "familie.ged")
    monkeypatch.setattr(gedcom_media.Path, "resolve", spy)
    assert reason(media, ref)
    assert not any("angreifer" in path or path.startswith("D:") for path in touched)


def test_folder_missing_file_and_folder(folder):
    media = FolderMedia(folder / "familie.ged")
    assert "nicht gefunden" in reason(media, "fotos/fehlt.jpg")
    assert "nicht gefunden" in reason(media, "fotos")


def test_folder_rejects_symlink_outside(folder):
    link = folder / "fotos" / "link.txt"
    try:
        os.symlink(folder.parent / "geheim.txt", link)
    except OSError:
        pytest.skip("Symlinks brauchen unter Windows besondere Rechte")
    assert "außerhalb" in reason(FolderMedia(folder / "familie.ged"), "fotos/link.txt")


def test_folder_read_is_capped(folder, monkeypatch):
    monkeypatch.setattr(gedcom_media, "MAX_MEDIA_BYTES", 2)
    assert "groß" in reason(FolderMedia(folder / "familie.ged"), "fotos/opa.jpg")


def test_folder_never_loads_web_addresses(folder):
    assert "Netz" in reason(FolderMedia(folder / "familie.ged"), "http://example.org/opa.jpg")


# --- ohne Ordner (hochgeladene .ged) und Erkennung der Quelle ----------------------------------


def test_no_media_explains_why(tmp_path):
    assert "hochgeladen" in reason(NoMedia(), "fotos/opa.jpg")


def test_open_source_detects_zip_by_content(tmp_path):
    # Endung egal – erkannt wird am Inhalt.
    path = make_zip(tmp_path / "upload.ged", {"gedcom.ged": GED, "a.jpg": b"a"})
    with open_import_source(path, folder=False) as (data, media):
        assert data == GED
        assert media.read("a.jpg") == b"a"


def test_open_source_loose_ged(folder):
    with open_import_source(folder / "familie.ged", folder=True) as (data, media):
        assert data == GED
        assert media.read("fotos/opa.jpg") == b"opa"
    with open_import_source(folder / "familie.ged", folder=False) as (data, media):
        assert isinstance(media, NoMedia)

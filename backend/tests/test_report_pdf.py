"""PDF-Satz der Berichte (Plan 22, Tranche D)."""

import io
from datetime import date

import pytest
from PIL import Image
from pypdf import PdfReader

from stammbaum.services.photos import Crop
from stammbaum.services.reports.content import Entry, Line, Report, Section
from stammbaum.services.reports.pdf import _needs_break, _render, render_pdf

TODAY = date(2026, 12, 7)


def report(entries, footnotes=(), **fields):
    values = {
        "title": "Ahnenliste von Karl Berger",
        "summary": "1 Generation, 1 Person",
        "tree_name": "Familie Berger",
        "sections": [Section("1. Generation – Proband", entries)],
        "footnotes": list(footnotes),
    }
    values.update(fields)
    return Report(**values)


def pages_text(data):
    reader = PdfReader(io.BytesIO(data))
    return reader, [page.extract_text() for page in reader.pages]


def test_pdf_basics():
    entry = Entry(1, "1", "Karl Berger", [Line("* 12. März 1890 in Novi Sad", (1,))])
    result = render_pdf(report([entry], ["Taufbuch Novi Sad, S. 12"]), today=TODAY)
    assert result.data.startswith(b"%PDF-")
    reader, texts = pages_text(result.data)
    assert result.pages == len(reader.pages) == 1
    text = texts[0]
    assert "Ahnenliste von Karl Berger" in text
    assert "12. März 1890 in Novi Sad" in text
    assert "Taufbuch Novi Sad, S. 12" in text
    assert "Ahnengrün · Familie Berger · erstellt am 07.12.2026 · Seite 1 von 1" in text


def test_special_letters_are_readable():
    entry = Entry(1, "1", "Jelena Petrović-Kőrösi Straße", [])
    _, texts = pages_text(render_pdf(report([entry]), today=TODAY).data)
    assert "Jelena Petrović-Kőrösi Straße" in texts[0]


def test_markup_is_printed_literally():
    notes = "**fett** <b>kein HTML</b> __unter__"
    entry = Entry(1, "1", "<i>Name</i>", [], notes=notes)
    _, texts = pages_text(render_pdf(report([entry]), today=TODAY).data)
    assert "**fett** <b>kein HTML</b> __unter__" in texts[0]
    assert "<i>Name</i>" in texts[0]


def test_marriage_sign_is_drawn_not_written():
    entry = Entry(
        1,
        "1",
        "Karl Berger",
        [Line("⚭ 1912 in Graz")],
        partners=[Line("⚭ mit Anna Huber")],
        notes="Trauung ⚭ in Graz",
    )
    doc = _render(report([entry]), today=TODAY)
    assert doc.rings == 2  # an den Zeilenanfängen gezeichnet
    _, texts = pages_text(bytes(doc.output()))
    assert "⚭" not in texts[0]
    assert "1912 in Graz" in texts[0] and "mit Anna Huber" in texts[0]
    assert "Trauung oo in Graz" in texts[0]  # mitten im Text: genealogisches „oo“


def write_photo(path, size=(300, 400)):
    Image.new("RGB", size, (120, 80, 40)).save(path, "JPEG")
    return path


def test_photo_is_embedded(tmp_path):
    photo = write_photo(tmp_path / "1-0123abcd.jpg")
    with_photo = Entry(1, "1", "Karl Berger", [Line("* 1890")], photo=photo, crop=Crop(0, 0, 200))
    reader, _ = pages_text(render_pdf(report([with_photo]), today=TODAY).data)
    assert len(reader.pages[0].images) == 1
    image = reader.pages[0].images[0].image
    assert image.width == image.height  # Ausschnitt ist quadratisch


def test_without_photo_no_image(tmp_path):
    reader, _ = pages_text(render_pdf(report([Entry(1, "1", "A", [])]), today=TODAY).data)
    assert len(reader.pages[0].images) == 0


def test_broken_photo_is_skipped(tmp_path):
    broken = tmp_path / "1-0123abcd.jpg"
    broken.write_bytes(b"kein Bild")
    result = render_pdf(report([Entry(1, "1", "A", [], photo=broken)]), today=TODAY)
    reader, _ = pages_text(result.data)
    assert len(reader.pages[0].images) == 0


def test_large_photo_is_downscaled(tmp_path):
    photo = write_photo(tmp_path / "1-0123abcd.jpg", (3000, 3000))
    sheet = report([Entry(1, "", "A", [], photo=photo)], title="Personenblatt: A")
    reader, _ = pages_text(render_pdf(sheet, today=TODAY).data)
    assert reader.pages[0].images[0].image.width <= 600


def test_see_entry_and_empty_hint():
    entries = [Entry(1, "1", "A", []), Entry(1, "8", "A", see="siehe Nr. 1")]
    data = render_pdf(report(entries, empty_hint="Keine Vorfahren eingetragen."), today=TODAY)
    _, texts = pages_text(data.data)
    assert "siehe Nr. 1" in texts[0]
    assert "Keine Vorfahren eingetragen." in texts[0]


def test_many_entries_make_pages_without_lonely_heads():
    entries = [
        Entry(i, str(i), f"Person {i}", [Line("* 1890 in Wien"), Line("† 1960 in Graz")])
        for i in range(1, 301)
    ]
    doc = _render(report(entries), today=TODAY)
    data = bytes(doc.output())
    reader, texts = pages_text(data)
    assert len(reader.pages) > 5
    assert doc.lonely_heads == 0
    assert f"Seite 1 von {len(reader.pages)}" in texts[0]
    assert "Ahnenliste von Karl Berger" in texts[1]  # Kopfzeile ab Seite 2


def test_needs_break():
    assert _needs_break(height_left=5, needed=10)
    assert not _needs_break(height_left=10, needed=10)


@pytest.mark.parametrize("indent", [0, 3, 40])
def test_deep_indent_still_fits(indent):
    entry = Entry(1, "1.1.1", "Sehr langer Name " * 5, [Line("* 1890")], indent=indent)
    result = render_pdf(report([entry]), today=TODAY)
    assert result.pages >= 1


def test_photo_with_too_many_pixels_is_skipped(tmp_path, monkeypatch):
    """Sicherheit: Fotos aus einer wiederhergestellten Sicherung sind ungeprüft – ein Bild mit
    riesiger Pixelzahl (klein gepackt) darf nicht dekodiert werden (Speicher)."""
    import stammbaum.services.reports.pdf as pdf_module

    huge = tmp_path / "1-0123abcd.png"
    Image.new("1", (8000, 7000)).save(huge)  # 56 Megapixel, Datei nur wenige KB
    opened = []
    monkeypatch.setattr(Image.Image, "load", lambda self: opened.append(self.size))
    assert pdf_module._photo_jpeg(huge, None, 200) is None
    assert opened == []  # gar nicht erst dekodiert

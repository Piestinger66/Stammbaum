"""PDF-Satz der Berichte mit fpdf2 (Plan 22).

Setzt nur, was content.py liefert – Anonymisierung und Auswahl sind dort schon entschieden.

Sicherheit: Namen und Anmerkungen können aus fremden GEDCOM-Dateien stammen. Deshalb nur
`write`/`cell`/`multi_cell` ohne Markdown, nie `write_html` – „**fett**“ oder „<b>“ erscheinen
wörtlich. Fotos kommen nur als von content.py geprüfte Pfade, werden mit Pillow geöffnet (höchstens
MAX_PIXELS wie beim Hochladen, geprüft vor dem Dekodieren), auf den Ausschnitt
zugeschnitten und verkleinert neu als JPEG eingebettet (ohne Metadaten wie GPS); was sich
nicht öffnen lässt, entfällt still.

Ehezeichen (Nutzerwahl 2026-12-07): Noto Sans hat kein „⚭“. Am Zeilenanfang werden zwei
verschlungene Ringe gezeichnet, mitten im Text steht das genealogische „oo“.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from stammbaum.config import FONT_DIR
from stammbaum.services.photos import MAX_PIXELS, Crop, crop_fits, default_crop
from stammbaum.services.reports import text
from stammbaum.services.reports.content import Entry, Line, Report

FONT = "NotoSans"
APP_NAME = "Ahnengrün"

MARGIN = 20.0  # mm
LINE = 5.0  # Zeilenhöhe Fließtext
BODY = 10  # pt
GAP = 2.5  # Abstand zwischen Einträgen
INDENT = 5.0  # mm je Generation (Nachkommenliste) bzw. Kinder im Personenblatt
MAX_INDENT = 10  # tiefer wird nicht weiter eingerückt – sonst bliebe kein Platz für Text
PHOTO_SHEET = (45.0, 600)  # Personenblatt: Breite in mm, größte Kantenlänge in Pixeln
PHOTO_LIST = (18.0, 200)  # Listen
PHOTO_GAP = 4.0
GREY = (110, 110, 110)
RING_RADIUS = 1.0  # mm
MARRIAGE_INLINE = "oo"


@dataclass(frozen=True)
class RenderedPdf:
    data: bytes
    pages: int


def _needs_break(height_left: float, needed: float) -> bool:
    """Neue Seite, wenn ein Block (Kopf samt erster Zeile, ggf. Foto) nicht mehr passt."""
    return height_left < needed


def _clean(value: str) -> str:
    """Zeichen ohne Glyphe in der Schrift ersetzen."""
    return value.replace(text.MARRIAGE, MARRIAGE_INLINE)


def _photo_jpeg(path: Path, crop: Crop | None, max_px: int) -> io.BytesIO | None:
    """Quadratischer, verkleinerter JPEG-Ausschnitt; None, wenn das Bild nicht lesbar ist."""
    try:
        with Image.open(path) as image:  # liest nur den Kopf – noch nicht dekodiert
            width, height = image.size
            # Fotos aus einer wiederhergestellten Sicherung sind nicht geprüft: dieselbe Grenze
            # wie beim Hochladen, sonst sprengt ein klein gepacktes Riesenbild den Speicher.
            if width * height > MAX_PIXELS:
                return None
            image.load()
            if crop is None or not crop_fits(crop, width, height):
                crop = default_crop(width, height)
            box = (crop.left, crop.top, crop.left + crop.size, crop.top + crop.size)
            square = image.crop(box).convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    square.thumbnail((max_px, max_px))
    buffer = io.BytesIO()
    square.save(buffer, "JPEG", quality=85)
    buffer.seek(0)
    return buffer


class _Doc(FPDF):
    def __init__(self, report: Report, today: date) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.report = report
        self.today = today
        self.rings = 0  # gezeichnete Ehezeichen (für Tests)
        self.lonely_heads = 0  # Eintragsköpfe ohne folgende Zeile auf derselben Seite (Tests)
        for style, name in (("", "Regular"), ("B", "Bold"), ("I", "Italic")):
            self.add_font(FONT, style, FONT_DIR / f"NotoSans-{name}.ttf")
        self.set_margins(MARGIN, MARGIN, MARGIN)
        self.set_auto_page_break(True, margin=MARGIN)
        self.set_title(_clean(report.title))
        self.set_creator(APP_NAME)
        self.set_draw_color(0, 0, 0)

    # --- Kopf und Fuß --------------------------------------------------------------------------

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font(FONT, "I", 8)
        self.set_text_color(*GREY)
        self.set_y(MARGIN - 10)
        self.cell(0, 5, _clean(self.report.title), align="L")
        self.set_text_color(0, 0, 0)
        self.set_y(MARGIN)

    def footer(self) -> None:
        self.set_y(-MARGIN + 6)
        self.set_font(FONT, "", 8)
        self.set_text_color(*GREY)
        parts = [APP_NAME, self.report.tree_name.strip(), f"erstellt am {self.today:%d.%m.%Y}"]
        parts.append(f"Seite {self.page_no()} von {self.str_alias_nb_pages}")
        self.cell(0, 5, _clean(" · ".join(p for p in parts if p)), align="C")
        self.set_text_color(0, 0, 0)

    # --- Bausteine -----------------------------------------------------------------------------

    def space_left(self) -> float:
        return self.page_break_trigger - self.y

    def ensure(self, needed: float) -> None:
        if _needs_break(self.space_left(), needed):
            self.add_page()

    def refs(self, numbers: tuple[int, ...]) -> None:
        if not numbers:
            return
        self.char_vpos = "SUP"
        self.write(LINE, ",".join(str(n) for n in numbers))
        self.char_vpos = "LINE"

    def draw_rings(self) -> None:
        """Zwei verschlungene Ringe in Schrifthöhe an der aktuellen Stelle."""
        r = RING_RADIUS
        # Text beginnt um den Zellenrand eingerückt – die Ringe sollen bündig darüber stehen.
        x, middle = self.x + self.c_margin, self.y + LINE * 0.55
        self.set_line_width(0.25)
        self.circle(x + r, middle, r)
        self.circle(x + 2.2 * r, middle, r)
        self.set_x(x + 3.2 * r + 1.2)
        self.rings += 1

    def text_line(self, line: Line) -> None:
        self.set_x(self.l_margin)
        self.set_font(FONT, "", BODY)
        value = line.text
        if value.startswith(text.MARRIAGE):
            self.draw_rings()
            value = value[len(text.MARRIAGE) :].lstrip()
        if value:
            self.write(LINE, _clean(value))
        self.refs(line.refs)
        self.ln(LINE)

    def heading(self, value: str, size: int = 12) -> None:
        self.ln(2)
        self.set_font(FONT, "B", size)
        self.multi_cell(0, 6.5, _clean(value), align="L", new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    # --- Inhalt --------------------------------------------------------------------------------

    def title_block(self) -> None:
        self.set_font(FONT, "B", 16)
        self.multi_cell(0, 8, _clean(self.report.title), align="L", new_x="LMARGIN", new_y="NEXT")
        if self.report.summary:
            self.set_font(FONT, "", BODY)
            self.set_text_color(*GREY)
            self.cell(0, LINE, _clean(self.report.summary), new_x="LMARGIN", new_y="NEXT")
            self.set_text_color(0, 0, 0)
        self.ln(3)

    def entry(self, entry: Entry) -> None:
        width, max_px = PHOTO_SHEET if entry.number == "" else PHOTO_LIST
        photo = None
        if entry.photo is not None and entry.see is None:
            photo = _photo_jpeg(entry.photo, entry.crop, max_px)
        has_more = bool(entry.lines or entry.partners or entry.notes)
        needed = LINE * (2 if has_more else 1)
        if photo is not None:
            needed = max(needed, width + 1)
        self.ensure(needed)

        top, page = self.y, self.page
        left = MARGIN + min(entry.indent, MAX_INDENT) * INDENT
        if photo is not None:
            self.image(photo, x=self.w - MARGIN - width, y=top, w=width, h=width)
            self.set_right_margin(MARGIN + width + PHOTO_GAP)
        self.set_left_margin(left)
        self.set_x(left)

        self.set_font(FONT, "B", BODY)
        if entry.number:
            self.write(LINE, f"{entry.number}  ")
        self.write(LINE, _clean(entry.name))
        self.refs(entry.name_refs)
        if entry.see:
            self.set_font(FONT, "I", BODY)
            self.write(LINE, f" – {_clean(entry.see)}")
        self.ln(LINE)
        if has_more and _needs_break(self.space_left(), LINE):
            self.lonely_heads += 1

        for line in entry.lines:
            self.text_line(line)
        for line in entry.partners:
            self.text_line(line)
        if entry.notes:
            self.set_x(left)
            self.set_font(FONT, "I", BODY)
            self.write(LINE, "Anmerkungen: ")
            self.set_font(FONT, "", BODY)
            self.write(LINE, _clean(entry.notes))
            self.ln(LINE)

        self.set_left_margin(MARGIN)
        self.set_right_margin(MARGIN)
        if photo is not None and self.page == page:
            self.set_y(max(self.y, top + width))
        self.ln(GAP)

    def sections(self) -> None:
        for section in self.report.sections:
            if section.heading:
                self.ensure(6.5 + 3 + LINE * 2)
                self.heading(section.heading)
            for entry in section.entries:
                self.entry(entry)
        if self.report.empty_hint:
            self.set_font(FONT, "I", BODY)
            self.multi_cell(
                0, LINE, _clean(self.report.empty_hint), align="L", new_x="LMARGIN", new_y="NEXT"
            )

    def footnotes(self) -> None:
        if not self.report.footnotes:
            return
        self.ln(3)
        self.ensure(6.5 + 3 + LINE)
        self.heading("Quellen")
        for number, note in enumerate(self.report.footnotes, start=1):
            self.set_font(FONT, "", 9)
            self.cell(8, 4.5, f"{number}.")
            self.multi_cell(0, 4.5, _clean(note), align="L", new_x="LMARGIN", new_y="NEXT")


def _render(report: Report, today: date) -> _Doc:
    doc = _Doc(report, today)
    doc.add_page()
    doc.title_block()
    doc.sections()
    doc.footnotes()
    return doc


def render_pdf(report: Report, today: date | None = None) -> RenderedPdf:
    doc = _render(report, today or date.today())
    data = bytes(doc.output())
    return RenderedPdf(data=data, pages=len(doc.pages))

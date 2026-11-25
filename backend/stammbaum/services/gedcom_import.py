"""GEDCOM lesen, Schicht 2 (Plan 12, Schritt 4): Datensätze → Personen und Familien + Bericht.

Bekommt die Datensätze von gedcom_read.py und legt daraus Personen und Familien in der übergebenen
Sitzung an (ohne commit – das macht der Aufrufer, sobald alles geklappt hat).

Nichts geht still verloren: Was nicht in ein Feld passt (Taufe, Wohnort, Quellen, weitere Namen,
unlesbare Daten, Ereignisse der Familie …), wird eine Zeile in den Anmerkungen der Person, z. B.
„Taufe: 12.03.1890 in Augsburg“. Familien haben keine Anmerkungen – deren Zeilen bekommen beide
Partner („Verlobung (mit Maria Huber): 1913“). Der Bericht zählt diese Zeilen je Art und listet,
was gar nicht übernommen wurde (Fotos), welche Daten unlesbar waren und welche Fehler die Datei
hatte (Verweise ins Leere, Zyklen).

Abbildung im Einzelnen: siehe docs/plans/2026-11-14-plan12-gedcom-import.md.
"""

import html
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

from sqlalchemy.orm import Session

from stammbaum.db.models import (
    Citation,
    Family,
    FamilyChild,
    Person,
    Place,
    ResearchTask,
    Source,
)
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.domain.rules import would_create_cycle
from stammbaum.errors import DomainError
from stammbaum.schemas import FAMILY_FACTS, PERSON_FACTS
from stammbaum.services.gedcom_dates import format_german_date, parse_gedcom_date
from stammbaum.services.gedcom_media import MediaSource, MediaUnavailable, NoMedia
from stammbaum.services.gedcom_read import GedcomFile, Node
from stammbaum.services.photos import (
    Crop,
    crop_fits,
    crop_from_gedcom,
    default_crop,
    store_photo,
)
from stammbaum.services.places import PlaceResolver
from stammbaum.services.scans import store_scan

LABELS = {
    "BIRT": "Geburt", "DEAT": "Tod", "CHR": "Taufe", "BAPM": "Taufe", "CHRA": "Erwachsenentaufe",
    "BURI": "Beerdigung", "CREM": "Einäscherung", "ADOP": "Adoption", "CONF": "Konfirmation",
    "FCOM": "Erstkommunion", "BARM": "Bar Mizwa", "BASM": "Bat Mizwa", "BLES": "Segnung",
    "ORDN": "Ordination", "NATU": "Einbürgerung", "EMIG": "Auswanderung",
    "IMMI": "Einwanderung", "CENS": "Volkszählung", "PROB": "Testamentseröffnung",
    "WILL": "Testament", "GRAD": "Abschluss", "RETI": "Ruhestand", "RESI": "Wohnort",
    "EDUC": "Ausbildung", "RELI": "Religion", "NATI": "Herkunft", "CAST": "Stand",
    "DSCR": "Beschreibung", "PROP": "Besitz", "TITL": "Titel", "IDNO": "Kennnummer",
    "SSN": "Sozialversicherungsnummer", "NCHI": "Anzahl Kinder", "NMR": "Anzahl Ehen",
    "EVEN": "Ereignis", "FACT": "Merkmal", "OCCU": "Beruf", "MARR": "Hochzeit",
    "DIV": "Scheidung", "ENGA": "Verlobung", "MARB": "Aufgebot", "MARC": "Ehevertrag",
    "MARL": "Eheerlaubnis", "MARS": "Ehevereinbarung", "ANUL": "Annullierung",
    "DIVF": "Scheidungsantrag", "NOTE": "Anmerkung", "SOUR": "Quelle", "ADDR": "Adresse",
    "EMAIL": "E-Mail", "PHON": "Telefon", "WWW": "Webseite", "RESN": "Sperrvermerk",
    # Verordnungen der Kirche Jesu Christi der Heiligen der Letzten Tage (HLT)
    "BAPL": "HLT-Taufe", "CONL": "HLT-Konfirmation", "ENDL": "HLT-Begabung",
    "SLGC": "HLT-Siegelung an Eltern", "SLGS": "HLT-Siegelung an Ehepartner",
    "INIL": "HLT-Initiatorische Verordnung",
}  # fmt: skip
# Angaben innerhalb eines Ereignisses (neben DATE/PLAC)
DETAILS = {
    "AGE": "Alter", "CAUS": "Ursache", "AGNC": "Stelle", "ADDR": "Adresse", "TYPE": "Art",
    "RELI": "Religion", "PHON": "Telefon", "EMAIL": "E-Mail", "FAX": "Fax", "WWW": "Webseite",
    "TEMP": "Tempel", "STAT": "Status",
}  # fmt: skip
# Technisches ohne Wert für Menschen – wird still übergangen. SDATE = Sortierdatum (7.0).
IGNORED = {
    "CHAN", "CREA", "RIN", "RFN", "AFN", "REFN", "UID", "_UID", "SUBM", "ANCI", "DESI",
    "_FLGS", "_PRIM", "_UPD", "SDATE",
}  # fmt: skip
NOTE_TAGS = ("NOTE", "SNOTE")  # SNOTE = geteilte Notiz (7.0), ein Datensatz für viele
# ROLE einer Bezugsperson (7.0, ASSO)
ROLES = {
    "CHIL": "Kind", "CLERGY": "Geistlicher", "FATH": "Vater", "FRIEND": "Freund",
    "GODP": "Pate", "HUSB": "Ehemann", "MOTH": "Mutter", "MULTIPLE": "Mehrlingsgeschwister",
    "NGHBR": "Nachbar", "OFFICIATOR": "Amtsperson", "PARENT": "Elternteil",
    "SPOU": "Ehepartner", "WIFE": "Ehefrau", "WITN": "Zeuge",
}  # fmt: skip
# Gewissheit einer Eltern-Verknüpfung (7.0, FAMC.STAT)
LINK_STATUS = {"CHALLENGED": "angezweifelt", "DISPROVEN": "widerlegt", "PROVEN": "belegt"}
MEMBERS = {"HUSB": "Ehemann", "WIFE": "Ehefrau", "CHIL": "Kind"}
BIRTH_TYPES = {"birth", "maiden"}
RELATIONS = {"adopted": "adopted", "foster": "foster"}
SEX_VALUES = {"M": "M", "F": "F", "X": "X"}
LINK_NOTES = {"FAMC": "Anmerkung zu den Eltern", "FAMS": "Anmerkung zur Partnerschaft"}
KIND_TAG = "_SB_KIND"  # wie gedcom_export
SEX_TAG = "_SB_SEX"
FIELD_TAG = "_SB_FIELD"
CROP_TAG = "_SB_CROP"  # Bildausschnitt aus dem eigenen Export
FACT_TAG = "_SB_FACT"  # Plan 18: Beleg am Datensatz gehört zu dieser Angabe
URL_TAG = "_SB_URL"  # Plan 18: Link einer Quelle
PARISH_TAG = "_SB_PARISH"  # Plan 19: Kirchengemeinde eines Orts
PARISH_NOTE = "Kirchengemeinde: "  # lesbare Fassung aus dem eigenen Export (wird übersprungen)
MAX_COORDINATE_LENGTH = 30  # „N48.210712“ – längere Werte gar nicht erst auswerten
# Rechercheaufgaben (Plan 20), wie gedcom_export
TASK_TAG = "_SB_TASK"
PRIO_TAG = "_SB_PRIO"
DONE_TAG = "_SB_DONE"
WHERE_TAG = "_SB_WHERE"
PRIORITIES = {"high", "normal", "low"}
TASK_NOTE_MAX = 5000  # wie LongText in schemas.py


def parse_coordinate(text: str, positive: str, negative: str, limit: float) -> float | None:
    """GEDCOM-Koordinate „N48.21“/„S12,5“ (auch „-13.5“ ohne Himmelsrichtung) → Dezimalgrad.

    None bei Unlesbarem oder außerhalb ±limit. Bewusst ohne regulären Ausdruck: nur
    str-Methoden und float(), Länge begrenzt (Fremdeingabe).
    """
    value = text.strip().upper().replace(",", ".")
    if not value or len(value) > MAX_COORDINATE_LENGTH:
        return None
    sign = 1.0
    if value[0] in (positive, negative):
        sign = -1.0 if value[0] == negative else 1.0
        value = value[1:].strip()
    elif value[0] in "+-":
        sign = -1.0 if value[0] == "-" else 1.0
        value = value[1:]
    digits = value.replace(".", "", 1)
    if not digits or not digits.isascii() or not digits.isdigit():
        return None
    number = sign * float(value)
    return number if -limit <= number <= limit else None


_POINTER = re.compile(r"^@[^@\s]+@$")

# Fotos (Plan 14): FORM als Kürzel (5.5/5.5.1) oder Medientyp (7.0)
IMAGE_FORMS = {"jpg", "jpeg", "png", "webp", "image/jpeg", "image/png", "image/webp"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
PHOTO_ERRORS = {
    "invalid_image": "kein gültiges Bild (JPEG, PNG oder WebP)",
    "image_too_large": "zu groß (höchstens 20 MB und 50 Megapixel)",
}


@dataclass
class ImportReport:
    encoding: str
    source: str | None = None
    persons: int = 0
    families: int = 0
    in_notes: Counter[str] = field(default_factory=Counter)  # Art → Anzahl Zeilen
    dates: list[str] = field(default_factory=list)  # unlesbare Daten (stehen in Anmerkungen)
    not_imported: list[str] = field(default_factory=list)  # z. B. Fotos, die nicht gingen
    problems: list[str] = field(default_factory=list)  # Fehler in der Datei
    photos: int = 0  # übernommene Fotos (Plan 14)
    sources: int = 0  # übernommene Quellen (Plan 18)
    citations: int = 0  # übernommene Belege
    scans: int = 0  # übernommene Scans zu Belegen
    tasks: int = 0  # übernommene Rechercheaufgaben (Plan 20)


CropMaker = Callable[[int, int], Crop]  # (Breite, Höhe des gespeicherten Bildes) → Ausschnitt


@dataclass
class _MediaRef:
    """Ein Dateiverweis (OBJE/FILE) einer Person – Foto oder Zeile in den Anmerkungen."""

    file: str | None
    form: str = ""
    title: str = ""
    primary: bool = False  # _PRIM Y: vom Ersteller als Hauptbild markiert
    crop: CropMaker | None = None

    @property
    def label(self) -> str:
        name = self.file or "(ohne Namen)"
        return f"{name} ({self.title})" if self.title else name

    @property
    def is_image(self) -> bool:
        """Kommt als Foto in Frage? FORM entscheidet, sonst die Endung (wie beim Hochladen nur
        JPEG, PNG, WebP – Entscheidung des Nutzers 2026-11-15)."""
        if self.file is None:
            return False
        if self.form:
            return self.form.casefold() in IMAGE_FORMS
        return PurePosixPath(self.file.replace("\\", "/")).suffix.casefold() in IMAGE_SUFFIXES


def _number(node: Node, tag: str) -> int | None:
    try:
        return int((node.value_of(tag) or "").strip())
    except ValueError:
        return None


def _crop_maker(node: Node) -> CropMaker | None:
    """Ausschnitt am Verweis: eigener Export (_SB_CROP „links oben Größe“) oder 7.0-CROP."""
    own = (node.value_of(CROP_TAG) or "").split()
    if len(own) == 3 and all(part.isdigit() for part in own):
        crop = Crop(*(int(part) for part in own))
        return lambda width, height: (
            crop if crop_fits(crop, width, height) else default_crop(width, height)
        )
    rect = node.first("CROP")
    if rect is None:
        return None
    values = {tag.lower(): _number(rect, tag) for tag in ("TOP", "LEFT", "HEIGHT", "WIDTH")}
    return lambda width, height: crop_from_gedcom(width, height, **values)


@dataclass
class _Cite:
    """Beleg im Aufbau (Plan 18) – Person/Familie bekommen ihre Id erst beim flush."""

    fact: str
    source: Source
    page: str | None
    note: str | None
    scans: list[_MediaRef]


@dataclass
class _Draft:
    """Person im Aufbau – Anmerkungen werden erst am Ende zusammengesetzt."""

    person: Person
    texts: list[str] = field(default_factory=list)  # NOTE-Einträge
    lines: list[str] = field(default_factory=list)  # übernommene Angaben ohne eigenes Feld
    media: list[_MediaRef] = field(default_factory=list)  # Dateiverweise der Person
    cites: list[_Cite] = field(default_factory=list)  # Belege (Plan 18)
    tasks: list[ResearchTask] = field(default_factory=list)  # Rechercheaufgaben (Plan 20)


# Längen wie in db/models.py (Source, Citation); was übersteht, kommt in die Notiz.
SOURCE_TEXT_MAX = 300


def _cut(text: str) -> tuple[str, str | None]:
    """(gekürzter Text, voller Text falls gekürzt)."""
    if len(text) <= SOURCE_TEXT_MAX:
        return text, None
    return text[: SOURCE_TEXT_MAX - 1] + "…", text


def _join(*parts: str | None) -> str | None:
    return "\n".join(p for p in parts if p) or None


@dataclass
class _FamilyDraft:
    xref: str
    record: Node
    partners: list[str | None] = field(default_factory=lambda: [None, None])
    children: list[str] = field(default_factory=list)
    relations: dict[str, str] = field(default_factory=dict)


def _clean(text: str) -> str:
    return " ".join(text.split())


# 7.0: ausdrücklich „kein Verweis“ (z. B. WIFE @VOID@ + PHRASE „unbekannt“) – kein Fehler
VOID = "@VOID@"


def _is_pointer(value: str) -> bool:
    return bool(_POINTER.match(value))


def _plain(value: str) -> str:
    """Wert ohne Zeiger und ohne "Y" (= Ereignis fand statt, Details unbekannt)."""
    return "" if _is_pointer(value) or value.strip().upper() == "Y" else value.strip()


# HTML in Notizen (MyHeritage u. a.): nur umwandeln, wenn wirklich Tags darin stehen.
_HTML_TAG = re.compile(
    r"</?(?:p|br|div|span|b|i|u|em|strong|font|a|li|ul|ol|h[1-6])\b[^>]*>", re.IGNORECASE
)


def _tags_end(text: str) -> int:
    """Ende des Bereichs, in dem Tags stehen können: bis einschließlich zum letzten „>“.

    Alle Tag-Muster enden auf „>“, dahinter passt also nichts. Würden sie trotzdem dort suchen,
    liefe [^>]* von jedem „<“ bis ans Textende – bei „<b<b<b…“ ohne „>“ quadratische Laufzeit
    (eine präparierte GEDCOM-Notiz könnte den Import so stundenlang blockieren)."""
    return text.rfind(">") + 1


def _sub_tags(pattern: str, repl: str, text: str, flags: int = 0) -> str:
    """re.sub für Tag-Muster, nur bis _tags_end – gleiches Ergebnis, aber lineare Laufzeit."""
    end = _tags_end(text)
    return re.sub(pattern, repl, text[:end], flags=flags) + text[end:]


def _html_to_text(text: str) -> str:
    """HTML-Notiz → lesbarer Text: Absätze und Zeilenumbrüche bleiben, Tags und &nbsp; nicht."""
    if not _HTML_TAG.search(text, 0, _tags_end(text)):
        return text
    text = text.replace("\n", " ")  # Zeilenumbrüche im Quelltext bedeuten in HTML nichts
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = _sub_tags(r"</(?:p|div|li|h[1-6])>|<(?:p|div|h[1-6])\b[^>]*>", "\n\n", text, re.I)
    text = _sub_tags(r"<li\b[^>]*>", "\n- ", text, re.IGNORECASE)
    text = html.unescape(_sub_tags(r"<[^>]+>", "", text)).replace("\xa0", " ")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _full_name(given: str, surname: str) -> str:
    return " ".join(part for part in (given, surname) if part)


class _Importer:
    def __init__(
        self, session: Session, file: GedcomFile, media: MediaSource, photo_dir: Path | None
    ) -> None:
        self.session = session
        self.places = PlaceResolver(session)
        self._conflicting_places: set[str] = (
            set()
        )  # schon gemeldete Abweichungen  # Orte (Plan 19): gleicher Name → gleicher Ort
        self.file = file
        self.media = media
        self.photo_dir = photo_dir
        self.report = ImportReport(encoding=file.encoding, problems=list(file.problems))
        self.drafts: dict[str, _Draft] = {}
        self.families: list[_FamilyDraft] = []
        # Plan 18: Quellen nach Kennung bzw. – bei Text-Quellen ohne Datensatz – nach Titel
        self.sources: dict[str, Source] = {}
        self.text_sources: dict[str, Source] = {}
        self.family_cites: dict[int, list[_Cite]] = {}  # id(Family) → Belege

    # --- Hilfen für Texte --------------------------------------------------------------------

    def _note_text(self, node: Node, owner: str) -> str:
        if node.value == VOID:
            return ""
        if _is_pointer(node.value):
            record = self.file.by_xref.get(node.value)
            if record is None:
                self.report.problems.append(f"{owner}: Anmerkung {node.value} fehlt in der Datei.")
                return ""
            return _html_to_text(record.value.strip())
        return _html_to_text(node.value.strip())

    def _source_text(self, node: Node, owner: str) -> str:
        if node.value == VOID:
            title = ""
        elif _is_pointer(node.value):
            record = self.file.by_xref.get(node.value)
            if record is None:
                self.report.problems.append(f"{owner}: Quelle {node.value} fehlt in der Datei.")
                title = ""
            else:
                title = record.value_of("TITL") or record.value_of("ABBR") or record.value
        else:
            title = node.value
        parts = [_clean(title or ""), _clean(node.value_of("PAGE") or "")]
        return ", ".join(part for part in parts if part)

    # --- Quellen und Belege (Plan 18) ---------------------------------------------------------

    def _load_sources(self) -> None:
        """Alle SOUR-Datensätze als Quellen – auch unbenutzte (Übersicht bleibt vollständig)."""
        for record in self.file.records_of("SOUR"):
            if not record.xref or record.xref in self.sources:
                continue
            title_text = _clean(
                record.value_of("TITL") or record.value_of("ABBR") or record.value or ""
            )
            title, long_title = _cut(title_text or "(ohne Titel)")
            repository = call_number = None
            repo = record.first("REPO")
            if repo is not None:
                call_number = _cut(_clean(repo.value_of("CALN") or ""))[0] or None
                if _is_pointer(repo.value) and repo.value != VOID:
                    target = self.file.by_xref.get(repo.value)
                    if target is None:
                        self.report.problems.append(
                            f"Quelle {record.xref}: Archiv {repo.value} fehlt in der Datei."
                        )
                    else:
                        repository = _cut(_clean(target.value_of("NAME") or ""))[0] or None
            url = _clean(record.value_of(URL_TAG) or record.value_of("WWW") or "")
            notes = [
                self._note_text(n, f"Quelle {record.xref}")
                for n in record.children
                if n.tag in NOTE_TAGS
            ]
            if url and not url.casefold().startswith(("http://", "https://")):
                notes.append(f"Link: {url}")
                url = ""
            source = Source(
                title=title,
                author=_cut(_clean(record.value_of("AUTH") or ""))[0] or None,
                repository=repository,
                call_number=call_number,
                url=url[:2000] or None,
                note=_join(long_title, *notes),
            )
            self.session.add(source)
            self.sources[record.xref] = source
        self.report.sources = len(self.sources)

    def _cite(self, node: Node, fact: str, owner: str) -> _Cite | None:
        """Beleg aus "SOUR @S1@" (mit PAGE, NOTE, DATA/TEXT, OBJE) oder "SOUR Text"."""
        if node.value == VOID:
            return None
        if _is_pointer(node.value):
            source = self.sources.get(node.value)
            if source is None:
                self.report.problems.append(f"{owner}: Quelle {node.value} fehlt in der Datei.")
                return None
        else:
            text = _clean(node.value)
            if not text:
                return None
            source = self.text_sources.get(text)
            if source is None:
                title, long_title = _cut(text)
                source = Source(title=title, note=long_title)
                self.session.add(source)
                self.text_sources[text] = source
                self.report.sources += 1
        page, long_page = _cut(_clean(node.value_of("PAGE") or ""))
        notes = [self._note_text(n, owner) for n in node.children if n.tag in NOTE_TAGS]
        data = node.first("DATA")
        texts = [_clean(t.value) for t in (data.all("TEXT") if data is not None else [])]
        texts += [_clean(t.value) for t in node.all("TEXT")]  # 5.5.1: TEXT direkt am Beleg
        scans = [ref for child in node.all("OBJE") for ref in self._media(child)]
        return _Cite(
            fact=fact,
            source=source,
            page=page or None,
            note=_join(
                long_page and f"Fundstelle: {long_page}",
                *notes,
                *(f"Text: {t}" for t in texts if t),
            ),
            scans=scans,
        )

    def _file_name(self, value: str) -> str | None:
        """Dateiname, wie Menschen ihn lesen: 7.0 schreibt FILE als URI („Bront%C3%AB.jpg“) →
        dekodiert. In 5.5 bleibt er, wie er dasteht – ein „%“ kann dort wörtlich gemeint sein.
        Lesen klappt mit beiden Formen (gedcom_media versucht auch die dekodierte)."""
        name = _clean(value)
        return (unquote(name) if self.file.is_v7 else name) or None

    def _media(self, node: Node) -> list[_MediaRef]:
        """Verweise eines OBJE (Link auf Datensatz oder eingebettet), je FILE einer.

        Wo die Angaben stehen, hängt von der Version ab: FORM unter FILE (5.5.1, 7.0) oder unter
        OBJE (5.5); TITL ebenso; _PRIM am Link oder am Datensatz; CROP (7.0) am Link."""
        if node.value == VOID:
            return []
        record = self.file.by_xref.get(node.value) if _is_pointer(node.value) else node
        if record is None:
            return [_MediaRef(file=None)]  # Verweis ins Leere – bleibt als Hinweis stehen
        primary = any((n.value_of("_PRIM") or "").strip().upper() == "Y" for n in (node, record))
        crop = _crop_maker(node) or _crop_maker(record)
        refs = [
            _MediaRef(
                file=self._file_name(file.value),
                form=_clean(file.value_of("FORM") or record.value_of("FORM") or ""),
                title=_clean(file.value_of("TITL") or record.value_of("TITL") or ""),
                primary=primary,
                crop=crop,
            )
            for file in record.all("FILE")
        ]
        return refs or [_MediaRef(file=None)]

    @staticmethod
    def _date_parts(node: Node) -> tuple[FuzzyDate | None, str, str, str]:
        """(gelesenes Datum, Originaltext, Uhrzeit, Wortlaut). TIME und PHRASE gibt es seit 7.0."""
        date = node.first("DATE")
        if date is None:
            return None, "", "", ""
        raw = _clean(date.value)
        parsed = parse_gedcom_date(raw) if raw else None
        return (
            parsed,
            raw,
            _clean(date.value_of("TIME") or ""),
            _clean(date.value_of("PHRASE") or ""),
        )

    def _date_text(self, node: Node) -> tuple[FuzzyDate | None, str]:
        """Datum eines Ereignisses: (gelesen, Text für Anmerkungen)."""
        parsed, raw, time, phrase = self._date_parts(node)
        text = format_german_date(parsed) if parsed else raw
        text = " ".join(part for part in (text, time) if part)
        if phrase:
            text = f"{text} („{phrase}“)" if text else f"„{phrase}“"
        return parsed, text

    def _field_date(self, node: Node, who: str, label: str) -> tuple[FuzzyDate | None, list[str]]:
        """Datum für ein Feld (Geburt, Tod, Hochzeit …) plus das, was nicht ins Feld passt:
        unlesbarer Originaltext (auch im Bericht), Uhrzeit, Wortlaut."""
        parsed, raw, time, phrase = self._date_parts(node)
        extras: list[str] = []
        if raw and parsed is None:
            self.report.dates.append(f"{who}: {label} „{raw}“")
            extras.append(raw)
        if time:
            extras.append(f"Uhrzeit {time}")
        if phrase:
            extras.append(f"„{phrase}“")
        return parsed, extras

    def _details(
        self,
        node: Node,
        owner: str,
        *,
        skip_type: bool = False,
        cites: tuple[list[_Cite], str] | None = None,
        place: Place | None = None,
    ) -> list[str]:
        """Angaben eines Ereignisses außer Datum und Ort, in Dateireihenfolge. Mit `cites`
        (Liste, Angabe) werden Quellen zu Belegen statt zu Zeilen „Quelle: …“ (Plan 18). Mit
        `place` landen Koordinaten, Kirchengemeinde und Notiz am Ort statt in Zeilen (Plan 19)."""
        out: list[str] = []
        for child in node.children:
            if child.tag == "DATE" or (skip_type and child.tag == "TYPE"):
                continue
            if child.tag == "PLAC":
                out += self._place_extras(child, owner, place)
            elif child.tag in NOTE_TAGS:
                text = self._note_text(child, owner)
                out.append(f"Anmerkung: {text}" if text else "")
            elif child.tag == "ASSO":
                text = self._associate(child)
                out.append(f"Bezugsperson: {text}" if text else "")
            elif child.tag == "FAMC" and node.tag == "ADOP" and child.value_of("ADOP"):
                # "2 FAMC @F1@ / 3 ADOP HUSB" – wer adoptiert hat
                by = child.value_of("ADOP").strip().upper()
                text = {"HUSB": "vom Ehemann", "WIFE": "von der Ehefrau", "BOTH": "von beiden"}
                out.append(f"adoptiert {text.get(by, _clean(by))}")
            elif child.tag in MEMBERS and child.value_of("AGE"):
                # Alter der Partner bei einem Familienereignis: "2 HUSB / 3 AGE 25y"
                out.append(f"Alter {MEMBERS[child.tag]}: {_clean(child.value_of('AGE') or '')}")
            elif child.tag == "SOUR" and cites is not None and child.value != VOID:
                if cite := self._cite(child, cites[1], owner):
                    cites[0].append(cite)
            elif child.tag == "SOUR":
                text = self._source_text(child, owner)
                out.append(f"Quelle: {text}" if text else "")
            elif child.tag == "OBJE":
                out += [f"Datei: {ref.label}" for ref in self._media(child)]
            elif child.tag in DETAILS and child.value.strip():
                out.append(f"{DETAILS[child.tag]}: {_clean(child.value.replace(chr(10), ', '))}")
        return [part for part in out if part]

    def _place_extras(self, plac: Node, owner: str, place: Place | None = None) -> list[str]:
        """Was am Ort hängt: Koordinaten, Übersetzungen/Umschriften, Notizen.

        Mit `place` (Plan 19) gehen Koordinaten, Kirchengemeinde (_SB_PARISH) und die erste Notiz
        in den Ort; der erste Wert gewinnt. Was dort nicht hinpasst (abweichende Notiz,
        unlesbare Koordinaten), bleibt eine Zeile wie bisher.
        """
        out: list[str] = []
        parish = _clean(plac.value_of(PARISH_TAG) or "")
        if place is not None and parish and not place.parish:
            place.parish = parish
        for child in plac.children:
            if child.tag == "MAP":
                coordinates = [_clean(child.value_of(t) or "") for t in ("LATI", "LONG")]
                if place is not None and self._place_coordinates(place, *coordinates):
                    continue
                if any(coordinates):
                    out.append("Koordinaten: " + ", ".join(c for c in coordinates if c))
            elif child.tag == "TRAN" and child.value.strip():
                lang = _clean(child.value_of("LANG") or "")
                out.append(f"Ort auch: {_clean(child.value)}" + (f" ({lang})" if lang else ""))
            elif child.tag in NOTE_TAGS and (text := self._note_text(child, owner)):
                if place is None:
                    out.append(f"Anmerkung zum Ort: {text}")
                elif parish and text == PARISH_NOTE + parish:
                    continue  # lesbare Fassung der Kirchengemeinde aus dem eigenen Export
                elif not place.note:
                    place.note = text
                elif place.note != text:
                    out.append(f"Anmerkung zum Ort: {text}")
        return out

    def _place_coordinates(self, place: Place, lati: str, long: str) -> bool:
        """Koordinaten in den Ort übernehmen. False = unlesbar (bleibt Zeile in den Anmerkungen).
        Abweichende Koordinaten für denselben Ort: erste bleiben, Bericht nennt den Ort einmal."""
        latitude = parse_coordinate(lati, "N", "S", 90)
        longitude = parse_coordinate(long, "E", "W", 180)
        if latitude is None or longitude is None:
            if lati or long:
                self.report.problems.append(
                    f"Ort {place.name}: unlesbare Koordinaten „{lati}, {long}“ "
                    "(stehen in den Anmerkungen)."
                )
            return False
        if place.latitude is None or place.longitude is None:
            place.latitude, place.longitude = latitude, longitude
        elif (
            abs(place.latitude - latitude) > 1e-6 or abs(place.longitude - longitude) > 1e-6
        ) and place.name_key not in self._conflicting_places:
            self._conflicting_places.add(place.name_key)
            self.report.problems.append(
                f"Ort {place.name}: abweichende Koordinaten in der Datei – die ersten wurden "
                "behalten."
            )
        return True

    def _associate(self, node: Node) -> str:
        """Bezugsperson (ASSO) als „Name (Rolle)“. 5.5.1: RELA ist Freitext; 7.0: ROLE ist ein
        Aufzählungswert (OTHER + PHRASE = eigener Text), PHRASE an ASSO beschreibt die Person
        (z. B. bei @VOID@ – die Person steht nicht in der Datei)."""
        name = self._person_name(node.value) or _clean(node.value_of("PHRASE") or "")
        role_node = node.first("ROLE")
        relation = _clean(node.value_of("RELA") or "")
        if role_node is not None:
            role = role_node.value.strip().upper()
            phrase = _clean(role_node.value_of("PHRASE") or "")
            relation = phrase or ROLES.get(role, "") or _clean(role_node.value)
        if not name:
            return ""
        return f"{name} ({relation})" if relation else name

    @staticmethod
    def _exid(node: Node) -> str:
        """Externe Kennung (7.0), z. B. FamilySearch-ID: „KWCB-QX3 (https://…)“ (Nutzerwunsch)."""
        value, kind = _clean(node.value), _clean(node.value_of("TYPE") or "")
        return f"{value} ({kind})" if value and kind else value

    def _person_name(self, value: str) -> str:
        """Name zu einem Verweis auf eine Person (oder Freitext bei 5.5-Programmen)."""
        if value == VOID:
            return ""
        if not _is_pointer(value):
            return _clean(value)
        record = self.file.by_xref.get(value)
        name_node = record.first("NAME") if record is not None else None
        return _full_name(*self._split_name(name_node)[:2]) if name_node else ""

    def _event_line(self, node: Node, owner: str) -> tuple[str, str]:
        """Ein ganzes Ereignis als (Art, Zeile), z. B. ("Taufe", "Taufe: 12.03.1890 in Ried")."""
        label = LABELS.get(node.tag, node.tag)
        skip_type = False
        if node.tag in ("EVEN", "FACT") and node.value_of("TYPE"):
            label, skip_type = _clean(node.value_of("TYPE") or ""), True
        _, date_text = self._date_text(node)
        place = _clean(node.value_of("PLAC") or "")
        when_where = " ".join(p for p in (date_text, f"in {place}" if place else "") if p)
        value = _clean(_plain(node.value).replace("\n", ", "))
        if node.tag == "NO":  # 7.0: "1 NO NATU" = es gab keine Einbürgerung
            label, value = "Nicht stattgefunden", LABELS.get(value, value)
        parts = [value, when_where, *self._details(node, owner, skip_type=skip_type)]
        text = ", ".join(part for part in parts if part)
        return label, f"{label}: {text}" if text else label

    # --- Personen ----------------------------------------------------------------------------

    def _names(self, indi: Node, draft: _Draft) -> None:
        person = draft.person
        names = indi.all("NAME")
        if not names:
            return

        def name_type(node: Node) -> str:
            return (node.value_of("TYPE") or "").strip().lower()

        birth = next((n for n in names if name_type(n) in BIRTH_TYPES), None)
        married = next((n for n in names if name_type(n) == "married"), None)
        primary = next((n for n in names if not name_type(n)), None) or next(
            (n for n in names if n is not birth and n is not married), names[0]
        )

        given, surname, suffix = self._split_name(primary)
        person.given_names, person.surname = given, surname
        title = primary.value_of("NPFX") or next(
            (n.value_of("NPFX") for n in names if n.value_of("NPFX")), None
        )
        person.title = _clean(title) if title else None

        marnm = primary.value_of("_MARNM") or indi.value_of("_MARNM")
        if birth is not None and birth is not primary:
            person.birth_name = self._split_name(birth)[1] or None
        elif married is not None and married is not primary:
            person.birth_name = surname or None
            person.surname = self._split_name(married)[1]
        elif marnm:
            person.birth_name = surname or None
            person.surname = self._split_name(Node(level=1, tag="NAME", value=marnm))[1] or (
                _clean(marnm)
            )

        nsfx = primary.value_of("NSFX")
        if nsfx or suffix:
            self._line(draft, "Namenszusatz", f"Namenszusatz: {_clean(nsfx or suffix)}")
        for other in names:
            if other in (primary, birth, married):
                continue
            other_given, other_surname, _ = self._split_name(other)
            self._line(
                draft, "Weiterer Name", f"Weiterer Name: {_full_name(other_given, other_surname)}"
            )
        for node in names:
            for tran in node.all("TRAN"):  # 7.0: Übersetzung/Umschrift, z. B. Kyrillisch → Latein
                text = _full_name(*self._split_name(tran)[:2])
                lang = _clean(tran.value_of("LANG") or "")
                if text:
                    line = f"Weiterer Name (Umschrift): {text}" + (f" ({lang})" if lang else "")
                    self._line(draft, "Weiterer Name", line)
        for node in names:
            nick = node.value_of("NICK")
            if nick:
                self._line(draft, "Rufname", f"Rufname: {_clean(nick)}")
        owner = self._owner(draft)
        for node in names:
            for child in node.children:
                if child.tag in NOTE_TAGS and (text := self._note_text(child, owner)):
                    self._line(draft, "Anmerkung zum Namen", f"Anmerkung zum Namen: {text}")
                elif child.tag == "SOUR" and child.value != VOID:
                    if cite := self._cite(child, "name", owner):
                        draft.cites.append(cite)
                elif child.tag == "SOUR" and (text := self._source_text(child, owner)):
                    self._line(draft, "Quelle zum Namen", f"Quelle zum Namen: {text}")

    @staticmethod
    def _split_name(node: Node) -> tuple[str, str, str]:
        """(Vornamen, Nachname, Zusatz). Text („Karl /Berger/“) und Teile (GIVN, SPFX + SURN)
        können sich widersprechen – es gewinnt, was mehr Wörter hat, bei Gleichstand die Teile."""
        # Possessiv (*+, ?+): kein Zurückgehen – sonst kostet ein langer Name mit Folgezeile
        # (CONT) quadratisch viel Zeit (ReDoS). Das Ergebnis bleibt dasselbe.
        match = re.match(r"^([^/]*+)/([^/]*+)/?+(.*+)$", node.value)
        if match:
            given, surname, suffix = (_clean(g) for g in match.groups())
        else:
            given, surname, suffix = _clean(node.value), "", ""
        givn = _clean(node.value_of("GIVN") or "")
        surn = _clean(node.value_of("SURN") or "")
        if surn:
            surn = _full_name(_clean(node.value_of("SPFX") or ""), surn)
        # Titel (NPFX) und Rufname (NICK) stehen oft mit im Text – sie sind keine Vornamen.
        extra = {
            word.strip("\"'()")
            for tag in ("NPFX", "NICK")
            for word in (node.value_of(tag) or "").split()
        }
        given_words = [w for w in given.split() if w.strip("\"'()") not in extra]

        def pick(part: str, text: str, words: int) -> str:
            return part if part and len(part.split()) >= words else text

        return (
            pick(givn, given, len(given_words)),
            pick(surn, surname, len(surname.split())),
            suffix,
        )

    def _line(self, draft: _Draft, label: str, line: str) -> None:
        draft.lines.append(line)
        self.report.in_notes[label] += 1

    def _main_event(
        self, node: Node, draft: _Draft, label: str, fact: str
    ) -> tuple[FuzzyDate | None, Place | None]:
        """Geburt/Tod ins Feld; Ort ins Ortsverzeichnis; Quellen als Belege; Unlesbares und
        weitere Angaben in die Anmerkungen."""
        owner = self._owner(draft)
        place = self.places.resolve(_clean(node.value_of("PLAC") or ""))
        parsed, extras = self._field_date(node, owner, label)
        extras += self._details(node, owner, cites=(draft.cites, fact), place=place)
        if extras:
            self._line(draft, label, f"{label}: {', '.join(extras)}")
        return parsed, place

    @staticmethod
    def _owner(draft: _Draft) -> str:
        p = draft.person
        return _full_name(p.given_names, p.surname) or "(ohne Namen)"

    def _reference(self, node: Node, draft: _Draft) -> None:
        """ALIA (dieselbe Person unter anderem Namen) und ASSO (Bezugsperson, z. B. Pate)."""
        if node.tag == "ALIA":
            if name := self._person_name(node.value):
                self._line(draft, "Alias", f"Alias: {name}")
        elif text := self._associate(node):
            self._line(draft, "Bezugsperson", f"Bezugsperson: {text}")

    def _parent_link(self, node: Node, draft: _Draft, owner: str) -> None:
        """Was an FAMC/FAMS hängt; die Verknüpfung selbst baut _collect_families. 7.0: PEDI
        OTHER + PHRASE (eigene Art der Beziehung), STAT (angezweifelt/widerlegt/belegt)."""
        for child in node.children:
            if child.tag in NOTE_TAGS and (text := self._note_text(child, owner)):
                self._line(draft, LINK_NOTES[node.tag], f"{LINK_NOTES[node.tag]}: {text}")
            elif child.tag == "PEDI" and (phrase := _clean(child.value_of("PHRASE") or "")):
                self._line(draft, "Beziehung zu den Eltern", f"Beziehung zu den Eltern: {phrase}")
            elif child.tag == "STAT" and node.tag == "FAMC":
                status = LINK_STATUS.get(child.value.strip().upper(), _clean(child.value))
                phrase = _clean(child.value_of("PHRASE") or "")
                text = f"{status} ({phrase})" if phrase else status
                self._line(draft, "Verknüpfung zu den Eltern", f"Verknüpfung zu den Eltern: {text}")

    def _person(self, indi: Node) -> _Draft:
        draft = _Draft(Person(given_names="", surname="", sex="U", deceased=False))
        person = draft.person
        self._names(indi, draft)
        owner = self._owner(draft)
        occupations: list[str] = []
        seen_birth = seen_death = False

        for node in indi.children:
            tag = node.tag
            if tag == "NAME" or tag in IGNORED or tag == "_MARNM":
                continue
            if tag in LINK_NOTES:
                self._parent_link(node, draft, owner)
            elif tag == "EXID":
                if text := self._exid(node):
                    self._line(draft, "Externe Kennung", f"Externe Kennung: {text}")
            elif tag in ("ALIA", "ASSO"):
                self._reference(node, draft)
            elif tag == "SEX":
                value = node.value.strip().upper()
                if (node.value_of(SEX_TAG) or "").strip().upper() == "X":
                    value = "X"
                person.sex = SEX_VALUES.get(value, "U")
            elif tag == "BIRT" and not seen_birth:
                seen_birth = True
                person.birth_date, person.birth_place_ref = self._main_event(
                    node, draft, "Geburt", "birth"
                )
            elif tag == "DEAT" and not seen_death:
                seen_death = True
                person.deceased = True
                person.death_date, person.death_place_ref = self._main_event(
                    node, draft, "Tod", "death"
                )
            elif tag == "OCCU" and _plain(node.value):
                occupations.append(_clean(node.value))
                for sour in node.all("SOUR"):
                    if cite := self._cite(sour, "occupation", owner):
                        draft.cites.append(cite)
            elif tag in NOTE_TAGS:
                text = self._note_text(node, owner)
                if text:
                    draft.texts.append(text)
            elif tag == "SOUR" and node.value != VOID:
                fact = (node.value_of(FACT_TAG) or "").strip()
                fact = fact if fact in PERSON_FACTS else "general"
                if cite := self._cite(node, fact, owner):
                    draft.cites.append(cite)
            elif tag == "SOUR":  # 7.0 @VOID@: bewusst keine Quelle – Fundstelle als Zeile
                text = self._source_text(node, owner)
                if text:
                    self._line(draft, "Quelle", f"Quelle: {text}")
            elif tag == "OBJE":
                draft.media += self._media(node)  # Foto oder Anmerkung: entscheidet _photos
            elif tag == TASK_TAG:
                if task := self._task(node, owner):
                    draft.tasks.append(task)
            elif tag.startswith("_"):
                value = _plain(node.value)
                if value:
                    self._line(draft, tag, f"{tag}: {_clean(value)}")
            else:
                if tag in ("DEAT", "BURI", "CREM"):
                    person.deceased = True
                label, line = self._event_line(node, owner)
                self._line(draft, label, line)

        person.occupation = ", ".join(occupations) or None
        return draft

    # --- Familien ----------------------------------------------------------------------------

    def _relation(self, child_xref: str, fam: _FamilyDraft, chil: Node | None) -> str:
        indi = self.file.by_xref.get(child_xref)
        if chil is not None:
            for tag in ("_FREL", "_MREL"):
                relation = RELATIONS.get((chil.value_of(tag) or "").strip().lower())
                if relation:
                    return relation
        if indi is not None:
            for famc in indi.all("FAMC"):
                if famc.value == fam.xref:
                    relation = RELATIONS.get((famc.value_of("PEDI") or "").strip().lower())
                    if relation:
                        return relation
            for adop in indi.all("ADOP"):
                if adop.value_of("FAMC") == fam.xref:
                    return "adopted"
        return "birth"

    def _collect_families(self) -> None:
        by_xref: dict[str, _FamilyDraft] = {}
        for record in self.file.records_of("FAM"):
            xref = record.xref or f"(Familie ohne Kennung, Zeile {record.line})"
            fam = _FamilyDraft(xref=xref, record=record)
            for slot, tag in enumerate(("HUSB", "WIFE")):
                ref = record.value_of(tag)
                if ref and self._known_person(ref, xref):
                    fam.partners[slot] = ref
            if fam.partners[0] is not None and fam.partners[0] == fam.partners[1]:
                fam.partners[1] = None
                self.report.problems.append(f"Familie {xref}: Partner {fam.partners[0]} doppelt.")
            for chil in record.all("CHIL"):
                if chil.value in fam.children or not self._known_person(chil.value, xref):
                    continue
                fam.children.append(chil.value)
                fam.relations[chil.value] = self._relation(chil.value, fam, chil)
            self.families.append(fam)
            if record.xref:
                by_xref[record.xref] = fam

        # Verknüpfungen, die nur an der Person stehen, ergänzen
        for indi in self.file.records_of("INDI"):
            if indi.xref not in self.drafts:
                continue
            for fams in indi.all("FAMS"):
                if fams.value == VOID:
                    continue
                fam = by_xref.get(fams.value)
                if fam is None:
                    self._missing_family(indi.xref, fams.value)
                elif indi.xref not in fam.partners:
                    if None in fam.partners:
                        sex = self.drafts[indi.xref].person.sex
                        order = (1, 0) if sex == "F" else (0, 1)
                        slot = next(i for i in order if fam.partners[i] is None)
                        fam.partners[slot] = indi.xref
                    else:
                        self.report.problems.append(
                            f"Familie {fam.xref}: hat schon zwei Partner – "
                            f"{self._owner(self.drafts[indi.xref])} nicht als dritter übernommen."
                        )
            for famc in indi.all("FAMC"):
                if famc.value == VOID:
                    continue
                fam = by_xref.get(famc.value)
                if fam is None:
                    self._missing_family(indi.xref, famc.value)
                elif indi.xref not in fam.children:
                    fam.children.append(indi.xref)
                    fam.relations[indi.xref] = self._relation(indi.xref, fam, None)

    def _known_person(self, ref: str, family_xref: str) -> bool:
        if ref in self.drafts:
            return True
        if ref == VOID:
            return False
        self.report.problems.append(f"Familie {family_xref}: Verweis {ref} führt ins Leere.")
        return False

    def _missing_family(self, person_xref: str, ref: str) -> None:
        owner = self._owner(self.drafts[person_xref])
        self.report.problems.append(f"{owner}: Familie {ref} fehlt in der Datei.")

    def _cut_cycles(self) -> None:
        parents: dict[str, list[str]] = {}
        for fam in self.families:
            partner_refs = [p for p in fam.partners if p is not None]
            for child in list(fam.children):
                if would_create_cycle(child, partner_refs, lambda x: parents.get(x, [])):
                    fam.children.remove(child)
                    self.report.problems.append(
                        f"{self._owner(self.drafts[child])} wäre Vorfahre von sich selbst – "
                        f"als Kind von Familie {fam.xref} weggelassen."
                    )
                else:
                    parents.setdefault(child, []).extend(partner_refs)

    def _family_lines(self, fam: _FamilyDraft, family: Family) -> list[Family]:
        """MARR/DIV in die Felder, alles andere als Zeilen an beide Partner. Heiratet das Paar
        nach einer Scheidung erneut (remarriage1.ged), wird daraus eine weitere Familie desselben
        Paares – so führt die App Wiederheiraten selbst. Liefert diese weiteren Familien."""
        record = fam.record
        lines: list[tuple[str, str]] = []
        current, extra = family, []  # current = Familie, zu der die nächste Heirat gehört

        def cites_of(target: Family) -> list[_Cite]:
            return self.family_cites.setdefault(id(target), [])

        married = divorced = False  # bezogen auf current
        for node in record.children:
            tag = node.tag
            if tag == KIND_TAG or tag in IGNORED:
                continue
            if tag in MEMBERS:  # 7.0: PHRASE beschreibt Partner/Kind, z. B. bei @VOID@
                if phrase := _clean(node.value_of("PHRASE") or ""):
                    lines.append(("Angabe", f"{MEMBERS[tag]}: {phrase}"))
            elif tag == "ASSO":
                if text := self._associate(node):
                    lines.append(("Bezugsperson", text))
            elif tag == "EXID":
                if text := self._exid(node):
                    lines.append(("Externe Kennung", text))
            elif tag == "MARR" and (not married or divorced):
                if married:  # erneute Heirat nach der Scheidung
                    current, divorced = Family(kind="unknown"), False
                    if not extra:
                        self.report.problems.append(
                            f"Familie {fam.xref}: erneute Heirat desselben Paares als eigene "
                            "Familie angelegt (Kinder stehen bei der ersten Ehe)."
                        )
                    extra.append(current)
                married = True
                current.kind = "marriage"
                parsed, extras = self._field_date(node, self._couple(fam), "Hochzeit")
                current.marriage_date = parsed
                current.marriage_place_ref = self.places.resolve(
                    _clean(node.value_of("PLAC") or "")
                )
                extras += self._details(
                    node,
                    fam.xref,
                    cites=(cites_of(current), "marriage"),
                    place=current.marriage_place_ref,
                )
                if extras:
                    lines.append(("Hochzeit", ", ".join(extras)))
            elif tag == "DIV" and not divorced:
                divorced = True
                parsed, extras = self._field_date(node, self._couple(fam), "Scheidung")
                current.end_date = parsed
                if parsed is None and not extras:
                    extras.append("Datum unbekannt")
                place = _clean(node.value_of("PLAC") or "")
                extras += [f"in {place}"] if place else []
                extras += self._details(node, fam.xref, cites=(cites_of(current), "end"))
                if extras:
                    lines.append(("Scheidung", ", ".join(extras)))
            elif tag == "EVEN" and (node.value_of(FIELD_TAG) or "").strip() in ("start", "end"):
                # Beginn/Ende einer Familie ohne Ehe aus dem eigenen Export
                label = _clean(node.value_of("TYPE") or "") or LABELS["EVEN"]
                parsed, extras = self._field_date(node, self._couple(fam), label)
                place = _clean(node.value_of("PLAC") or "")
                start = node.value_of(FIELD_TAG).strip() == "start"
                if start:
                    family.marriage_date = parsed
                    family.marriage_place_ref = self.places.resolve(place)
                else:
                    family.end_date = parsed
                fact = "marriage" if start else "end"
                extras += self._details(
                    node,
                    fam.xref,
                    skip_type=True,
                    cites=(cites_of(family), fact),
                    place=family.marriage_place_ref if start else None,
                )
                if extras:
                    lines.append((label, ", ".join(extras)))
            elif tag in NOTE_TAGS:
                text = self._note_text(node, fam.xref)
                if text:
                    lines.append(("Anmerkung", text))
            elif tag == "SOUR" and node.value != VOID:
                fact = (node.value_of(FACT_TAG) or "").strip()
                fact = fact if fact in FAMILY_FACTS else "general"
                if cite := self._cite(node, fact, f"Familie {fam.xref}"):
                    cites_of(family).append(cite)
            elif tag == "SOUR":
                text = self._source_text(node, fam.xref)
                if text:
                    lines.append(("Quelle", text))
            elif tag == "OBJE":
                # Familien haben kein Foto – die Dateien stehen bei beiden Partnern
                lines += [("Datei", ref.label) for ref in self._media(node)]
            elif tag.startswith("_"):
                value = _plain(node.value)
                if value:
                    lines.append((tag, _clean(value)))
            else:
                label, line = self._event_line(node, fam.xref)
                lines.append((label, line.partition(": ")[2]))

        if family.kind != "marriage" and (record.value_of(KIND_TAG) or "").strip() == (
            "partnership"
        ):
            family.kind = "partnership"
        self._lines_to_partners(fam, lines)
        return extra

    def _lines_to_partners(self, fam: _FamilyDraft, lines: list[tuple[str, str]]) -> None:
        partners = [self.drafts[p] for p in fam.partners if p is not None]
        for label, text in lines:
            if not partners:
                self.report.not_imported.append(f"Familie {fam.xref} ohne Partner: {label} {text}")
                continue
            for draft in partners:
                others = [self._owner(d) for d in partners if d is not draft]
                who = f"mit {others[0]}" if others else "mit unbekanntem Partner"
                line = f"{label} ({who}): {text}" if text else f"{label} ({who})"
                self._line(draft, label, line)

    def _couple(self, fam: _FamilyDraft) -> str:
        names = [self._owner(self.drafts[p]) for p in fam.partners if p is not None]
        return " & ".join(names) or f"Familie {fam.xref}"

    # --- Rechercheaufgaben (Plan 20) ----------------------------------------------------------

    def _task(self, node: Node, owner: str) -> ResearchTask | None:
        """ "_SB_TASK <Titel>" mit _SB_PRIO, _SB_DONE, _SB_WHERE, NOTE → Aufgabe (ohne Person).

        Unbekannte Priorität → normal; _SB_DONE mit Y oder unlesbarem Datum → erledigt ohne
        Datum; Überlanges gekürzt, der volle Text steht dann in der Notiz."""
        title, long_title = _cut(_clean(node.value))
        if not title:
            self.report.not_imported.append(f"{owner}: Rechercheaufgabe ohne Titel")
            return None
        location, long_location = _cut(_clean(node.value_of(WHERE_TAG) or ""))
        priority = (node.value_of(PRIO_TAG) or "").strip().casefold()
        task = ResearchTask(
            title=title,
            location=location or None,
            priority=priority if priority in PRIORITIES else "normal",
            done=False,
            done_at=None,
            created_at=datetime.now(),
        )
        done = node.first(DONE_TAG)
        if done is not None:
            task.done = True
            value = done.value.strip()
            if len(value) == 10:  # nur JJJJ-MM-TT auswerten (Fremdeingabe)
                try:
                    task.done_at = date.fromisoformat(value)
                except ValueError:
                    pass
            if task.done_at is None and value.upper() not in ("", "Y"):
                self.report.problems.append(
                    f"{owner}: Rechercheaufgabe „{title}“ – Datum „{value[:40]}“ unlesbar, "
                    "als erledigt ohne Datum übernommen."
                )
        notes = [self._note_text(n, owner) for n in node.children if n.tag in NOTE_TAGS]
        note = _join(*notes, long_title, long_location and f"Wo suchen: {long_location}")
        if note is not None and len(note) > TASK_NOTE_MAX:
            note = note[: TASK_NOTE_MAX - 1] + "…"
        task.note = note
        return task

    def _general_tasks(self) -> None:
        """Allgemeine Aufgaben: eigene Datensätze "0 @T1@ _SB_TASK <Titel>"."""
        for record in self.file.records_of(TASK_TAG):
            if task := self._task(record, "Allgemeine Rechercheaufgabe"):
                self.session.add(task)
                self.report.tasks += 1

    # --- Fotos (Plan 14) ---------------------------------------------------------------------

    def _photos(self, draft: _Draft) -> None:
        """Hauptbild als Foto speichern; alle übrigen Dateien als Zeile in die Anmerkungen.

        Hauptbild = erstes Bild mit _PRIM Y, sonst das erste Bild. Scheitert es, gibt es kein
        Foto – bewusst kein Ausweichen auf das nächste Bild, das wäre oft ein Urkunden-Scan."""
        images = [ref for ref in draft.media if ref.is_image]
        main = next((ref for ref in images if ref.primary), images[0] if images else None)
        for ref in draft.media:
            if ref is not main:
                self._line(draft, "Datei", f"Datei: {ref.label}")
                continue
            reason = self._store(draft.person, ref)
            if reason is None:
                self.report.photos += 1
            else:
                self._line(draft, "Datei", f"Datei: {ref.label} (Foto nicht übernommen)")
                self.report.not_imported.append(
                    f"{self._owner(draft)}: Foto „{ref.file}“ – {reason}"
                )

    def _store(self, person: Person, ref: _MediaRef) -> str | None:
        """Speichert das Foto; liefert None oder den Grund, warum es nicht ging."""
        try:
            data = self.media.read(ref.file or "")
            assert self.photo_dir is not None  # import_gedcom: ohne Fotoordner nur NoMedia
            store_photo(person, data, self.photo_dir, crop=ref.crop or default_crop)
        except MediaUnavailable as exc:
            return exc.reason
        except DomainError as exc:
            return PHOTO_ERRORS.get(exc.code, exc.message)
        return None

    def _citation(self, cite: _Cite, position: int, **owner: int) -> Citation:
        row = Citation(
            source=cite.source,
            fact=cite.fact,
            page=cite.page,
            note=cite.note,
            position=position,
            **owner,
        )
        self.session.add(row)
        return row

    def _scans(self, row: Citation, cite: _Cite, owner: str) -> None:
        """Bilder unter dem Beleg als Scans; andere Dateien und Fehler als Notiz bzw. Bericht."""
        others: list[str] = []
        for ref in cite.scans:
            if not ref.is_image or self.photo_dir is None:
                others.append(f"Datei: {ref.label}")
                continue
            try:
                store_scan(row, self.media.read(ref.file or ""), self.photo_dir)
                self.report.scans += 1
            except MediaUnavailable as exc:
                others.append(f"Datei: {ref.label}")
                if not isinstance(self.media, NoMedia):
                    self.report.not_imported.append(f"{owner}: Scan „{ref.file}“ – {exc.reason}")
            except DomainError as exc:
                others.append(f"Datei: {ref.label}")
                reason = PHOTO_ERRORS.get(exc.code, exc.message)
                self.report.not_imported.append(f"{owner}: Scan „{ref.file}“ – {reason}")
        if others:
            row.note = _join(row.note, *others)

    # --- Ablauf ------------------------------------------------------------------------------

    def run(self) -> ImportReport:
        head = next(iter(self.file.records_of("HEAD")), None)
        sour = head.first("SOUR") if head is not None else None
        if sour is not None:
            self.report.source = _clean(sour.value_of("NAME") or sour.value) or None

        self._load_sources()
        for indi in self.file.records_of("INDI"):
            xref = indi.xref or f"(ohne Kennung, Zeile {indi.line})"
            if xref in self.drafts:
                self.report.problems.append(f"Person {xref} steht doppelt in der Datei.")
                continue
            self.drafts[xref] = self._person(indi)

        self._collect_families()
        self._cut_cycles()

        # (Entwurf, Familie, mit Kindern?) – weitere Ehen desselben Paares ohne Kinder
        families: list[tuple[_FamilyDraft, Family, bool]] = []
        for fam in self.families:
            if not any(fam.partners) and not fam.children:
                self.report.problems.append(f"Familie {fam.xref} ist leer – übersprungen.")
                continue
            family = Family(kind="unknown")
            remarriages = self._family_lines(fam, family)
            families.append((fam, family, True))
            families += [(fam, again, False) for again in remarriages]

        for draft in self.drafts.values():
            self.session.add(draft.person)
        self.session.flush()  # Ids – der Dateiname eines Fotos beginnt mit der Id

        for draft in self.drafts.values():
            self._photos(draft)
            parts = ["\n".join(draft.texts), "\n".join(draft.lines)]
            draft.person.notes = "\n\n".join(part for part in parts if part) or None

        for fam, family, with_children in families:
            ids = [None if p is None else self.drafts[p].person.id for p in fam.partners]
            family.partner1_id, family.partner2_id = ids
            family.children = [
                FamilyChild(
                    child_id=self.drafts[child].person.id,
                    relation=fam.relations.get(child, "birth"),
                    position=index,
                )
                for index, child in enumerate(fam.children if with_children else [])
            ]
            self.session.add(family)
        self.session.flush()

        # Belege (Plan 18) – jetzt haben Personen und Familien ihre Ids
        made: list[tuple[Citation, _Cite, str]] = []
        for draft in self.drafts.values():
            for position, cite in enumerate(draft.cites, start=1):
                row = self._citation(cite, position, person_id=draft.person.id)
                made.append((row, cite, self._owner(draft)))
        for fam, family, _ in families:
            for position, cite in enumerate(self.family_cites.get(id(family), []), start=1):
                row = self._citation(cite, position, family_id=family.id)
                made.append((row, cite, f"Familie {self._couple(fam)}"))
        self.session.flush()
        for row, cite, owner in made:
            self._scans(row, cite, owner)
        self.session.flush()
        self.report.citations = len(made)

        # Rechercheaufgaben (Plan 20)
        for draft in self.drafts.values():
            for task in draft.tasks:
                task.person_id = draft.person.id
                self.session.add(task)
            self.report.tasks += len(draft.tasks)
        self._general_tasks()
        self.session.flush()

        self.report.persons = len(self.drafts)
        self.report.families = len(families)
        return self.report


def import_gedcom(
    session: Session,
    file: GedcomFile,
    *,
    media: MediaSource | None = None,
    photo_dir: Path | None = None,
) -> ImportReport:
    """Legt alle Personen und Familien der Datei in `session` an (flush, kein commit).

    Fotos (Plan 14) kommen aus `media` (Archiv oder Ordner der Datei) und landen in `photo_dir`.
    Ohne Quelle gilt die Datei als hochgeladen: Fotos stehen dann nur im Bericht."""
    if media is None or photo_dir is None:
        media = NoMedia()
    return _Importer(session, file, media, photo_dir).run()

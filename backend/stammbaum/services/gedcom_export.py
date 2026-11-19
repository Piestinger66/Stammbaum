"""Export im Format GEDCOM 5.5.1 oder 7.0 (Plan 16).

Bewusst in Kauf genommene Grenzen von 5.5.1:
- Geschlecht "divers" (X) existiert nicht → wird als U (unbekannt) exportiert.
- Nicht-eheliche Partnerschaften haben kein eigenes Ereignis → kein MARR/DIV, sondern
  "1 EVEN" mit "2 TYPE Partnerschaft"/"Trennung" (bei Art unbekannt "Verbindung"/"Trennung").
  Das gilt auch für 7.0.
- Gleichgeschlechtliche Paare: HUSB/WIFE folgen der Reihenfolge Partner 1/2.

Eigene Kennzeichen für die verlustfreie Rundreise Export → Import (Plan 12). Andere Programme
übergehen Unterstrich-Tags still:
- "2 _SB_SEX X" unter "1 SEX U" für divers (nur 5.5.1 – 7.0 kennt SEX X),
- "1 _SB_KIND partnership" an Familien, die Partnerschaft (keine Ehe) sind,
- "1 DEAT Y" (Standard) für "verstorben" ohne Datum und Ort,
- "2 _SB_FIELD start|end" unter diesen EVEN – Beginn/Ende einer Familie ohne Ehe,
- "2 _SB_CROP links oben Größe" am Foto (nur 5.5.1 – 7.0 hat CROP).
5.5.1: Zeilen über 255 Zeichen werden per CONC umbrochen, "@" wird überall verdoppelt.
7.0: keine Längengrenze und kein CONC; "@" nur am Anfang eines Werts verdoppelt; Fotos als
eigene OBJE-Datensätze mit Medientyp; Aufzählungswerte groß (PEDI ADOPTED, TYPE BIRTH).

Fotos (Plan 16): Verweise nur für Dateien, die der Aufrufer in `photos` nennt (sie liegen
wirklich vor und kommen mit ins Archiv). Ohne `photos` gibt es keine Verweise – sonst zeigten
sie ins Leere.

Datenschutz-Filter (Plan 9): Mit anonymize_living werden Lebende (siehe domain/living.py) zu
Platzhaltern "Lebend /Nachname/" – nur Geschlecht und Verknüpfungen bleiben, damit der Baum im
Zielprogramm zusammenhängt. Kein Foto. Familien mit lebendem Partner verlieren
Heirats-/Scheidungsdaten.
"""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from stammbaum.db.models import Family, Person
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.domain.living import is_living
from stammbaum.services.gedcom_dates import format_gedcom_date
from stammbaum.services.photos import MEDIA_TYPES, crop_of, is_valid_photo_name

Version = Literal["5.5.1", "7.0"]
VERSIONS: tuple[Version, ...] = ("5.5.1", "7.0")

SEX_551 = {"M": "M", "F": "F", "X": "U", "U": "U"}
SEX_7 = {"M": "M", "F": "F", "X": "X", "U": "U"}
# "birth" ist der Standard und wird nicht geschrieben.
PEDIGREE = {"adopted": "adopted", "foster": "foster"}

HEADER_551 = [
    "0 HEAD",
    "1 SOUR AHNENGRUEN",
    "2 NAME Ahnengrün",
    "1 SUBM @U1@",
    "1 GEDC",
    "2 VERS 5.5.1",
    "2 FORM LINEAGE-LINKED",
    "1 CHAR UTF-8",
]
FOOTER_551 = ["0 @U1@ SUBM", "1 NAME Ahnengrün", "0 TRLR"]
# 7.0: UTF-8 ist Pflicht (kein CHAR), FORM entfällt, SUBM ist freiwillig.
HEADER_7 = ["0 HEAD", "1 GEDC", "2 VERS 7.0", "1 SOUR AHNENGRUEN", "2 NAME Ahnengrün"]
FOOTER_7 = ["0 TRLR"]
LIVING_NAME = "Lebend"
PHOTO_DIR = "photos"  # Ordner der Fotos im Archiv (Plan 16) und in der Sicherung
# Eigene Kennzeichen (Plan 12) – der Import liest sie wieder.
SEX_TAG = "_SB_SEX"
KIND_TAG = "_SB_KIND"
FIELD_TAG = "_SB_FIELD"
CROP_TAG = "_SB_CROP"
MAX_LINE = 255
CHUNK = 200  # Wert je Zeile beim Umbrechen – lässt Platz für Ebene und Tag


@dataclass
class GedcomExport:
    text: str
    photos: list[str]  # tatsächlich verwiesene Fotodateien – genau diese gehören ins Archiv


def _person_ref(person_id: int) -> str:
    return f"@I{person_id}@"


def _family_ref(family_id: int) -> str:
    return f"@F{family_id}@"


def _media_ref(person_id: int) -> str:
    return f"@O{person_id}@"


@dataclass
class _Writer:
    """Sammelt die Zeilen; kennt die Unterschiede zwischen 5.5.1 und 7.0."""

    seven: bool
    photos: Collection[str]
    lines: list[str] = field(default_factory=list)
    media: list[str] = field(default_factory=list)  # 7.0: OBJE-Datensätze, am Ende geschrieben
    used: list[str] = field(default_factory=list)

    def esc(self, text: str) -> str:
        """5.5.1: jedes '@' verdoppeln. 7.0: nur ein '@' am Anfang des Werts."""
        if self.seven:
            return "@" + text if text.startswith("@") else text
        return text.replace("@", "@@")

    def enum(self, value: str) -> str:
        """Aufzählungswerte schreibt 7.0 groß (ADOPTED, BIRTH), 5.5.1 klein."""
        return value.upper() if self.seven else value

    def add(self, level: int, tag: str, value: str = "") -> None:
        """Zeile mit Wert, der noch maskiert werden muss (kein Verweis)."""
        self.lines.append(f"{level} {tag} {self.esc(value)}".rstrip())

    def event(self, tag: str, date: FuzzyDate | None, place: str | None) -> None:
        if date is None and not place:
            return
        self.lines.append(f"1 {tag}")
        if date is not None:
            self.lines.append(f"2 DATE {format_gedcom_date(date)}")
        if place:
            self.add(2, "PLAC", place)

    def note(self, text: str) -> None:
        first, *rest = text.replace("\r\n", "\n").split("\n")
        self.add(1, "NOTE", first)
        for line in rest:
            self.add(2, "CONT", line)

    def sex(self, sex: str) -> None:
        if self.seven:
            self.lines.append(f"1 SEX {SEX_7.get(sex, 'U')}")
            return
        self.lines.append(f"1 SEX {SEX_551.get(sex, 'U')}")
        if sex == "X":
            self.lines.append(f"2 {SEX_TAG} X")

    def name(self, given: str, surname: str) -> None:
        self.add(1, "NAME", f"{given} /{surname}/".strip())

    def person(
        self,
        person: Person,
        spouse_in: dict[int, list[int]],
        child_in: dict[int, list[tuple[int, str]]],
    ) -> None:
        given = person.given_names or ""
        surname = person.surname or ""
        self.lines.append(f"0 {_person_ref(person.id)} INDI")
        self.name(given, surname)
        if given:
            self.add(2, "GIVN", given)
        if surname:
            self.add(2, "SURN", surname)
        if person.title:
            self.add(2, "NPFX", person.title)
        if person.birth_name:
            self.name(given, person.birth_name)
            self.lines.append(f"2 TYPE {self.enum('birth')}")
        self.sex(person.sex)
        self.event("BIRT", person.birth_date, person.birth_place)
        self.event("DEAT", person.death_date, person.death_place)
        if person.deceased and person.death_date is None and not person.death_place:
            self.lines.append("1 DEAT Y")
        if person.occupation:
            self.add(1, "OCCU", person.occupation)
        if person.notes:
            self.note(person.notes)
        self.photo(person)
        self.links(person.id, spouse_in, child_in)

    def photo(self, person: Person) -> None:
        name = person.photo_path
        if not is_valid_photo_name(name) or name not in self.photos:
            return
        assert name is not None  # für mypy – is_valid_photo_name prüft das schon
        self.used.append(name)
        extension = name.rsplit(".", 1)[1]
        crop = crop_of(person)
        if self.seven:
            ref = _media_ref(person.id)
            self.lines.append(f"1 OBJE {ref}")
            if crop is not None:
                # Unser Ausschnitt ist ein Quadrat in Pixeln des Originals – genau 7.0-CROP.
                self.lines += [
                    "2 CROP",
                    f"3 TOP {crop.top}",
                    f"3 LEFT {crop.left}",
                    f"3 HEIGHT {crop.size}",
                    f"3 WIDTH {crop.size}",
                ]
            self.media += [
                f"0 {ref} OBJE",
                f"1 FILE {PHOTO_DIR}/{name}",
                f"2 FORM {MEDIA_TYPES[extension]}",
            ]
            return
        # 5.5.1 kennt "png"/"webp" nicht offiziell als FORM; gängige Programme lesen sie trotzdem.
        self.lines += ["1 OBJE", f"2 FILE {PHOTO_DIR}/{name}", f"3 FORM {extension}"]
        if crop is not None:
            # Bildausschnitt fürs Vorschaubild – eigene Angabe, 5.5.1 kennt keinen (Plan 14)
            self.lines.append(f"2 {CROP_TAG} {crop.left} {crop.top} {crop.size}")

    def links(
        self,
        person_id: int,
        spouse_in: dict[int, list[int]],
        child_in: dict[int, list[tuple[int, str]]],
    ) -> None:
        for family_id in spouse_in.get(person_id, []):
            self.lines.append(f"1 FAMS {_family_ref(family_id)}")
        for family_id, relation in child_in.get(person_id, []):
            self.lines.append(f"1 FAMC {_family_ref(family_id)}")
            if relation in PEDIGREE:
                self.lines.append(f"2 PEDI {self.enum(PEDIGREE[relation])}")

    def living_person(
        self,
        person: Person,
        spouse_in: dict[int, list[int]],
        child_in: dict[int, list[tuple[int, str]]],
    ) -> None:
        """Platzhalter für eine lebende Person: nur Nachname, Geschlecht und Verknüpfungen."""
        surname = person.surname or ""
        self.lines.append(f"0 {_person_ref(person.id)} INDI")
        self.add(1, "NAME", f"{LIVING_NAME} /{surname}/")
        if surname:
            self.add(2, "SURN", surname)
        self.sex(person.sex)
        self.links(person.id, spouse_in, child_in)

    def family(self, family: Family, sex_of: dict[int, str], hide_details: bool = False) -> None:
        self.lines.append(f"0 {_family_ref(family.id)} FAM")
        husband, wife = _spouse_roles(family, sex_of)
        if husband is not None:
            self.lines.append(f"1 HUSB {_person_ref(husband)}")
        if wife is not None:
            self.lines.append(f"1 WIFE {_person_ref(wife)}")
        for link in family.children:
            self.lines.append(f"1 CHIL {_person_ref(link.child_id)}")
        if family.kind == "partnership":
            self.lines.append(f"1 {KIND_TAG} partnership")
        if family.kind == "marriage":
            if hide_details:
                self.lines.append("1 MARR Y")  # Ehe erkennbar, aber ohne Datum/Ort eines Lebenden
                return
            if family.marriage_date is None and not family.marriage_place:
                self.lines.append("1 MARR Y")  # Ehe ist bekannt, Details nicht
            else:
                self.event("MARR", family.marriage_date, family.marriage_place)
            self.event("DIV", family.end_date, None)
        elif not hide_details:
            start = "Partnerschaft" if family.kind == "partnership" else "Verbindung"
            self.typed_event(start, "start", family.marriage_date, family.marriage_place)
            self.typed_event("Trennung", "end", family.end_date, None)

    def typed_event(
        self, type_: str, field_: str, date: FuzzyDate | None, place: str | None
    ) -> None:
        """Beginn/Ende einer Familie ohne Ehe: Standard-EVEN (lesbar für andere Programme) mit
        eigenem Kennzeichen, in welches Feld der Import es zurückschreibt."""
        if date is None and not place:
            return
        self.lines.append("1 EVEN")
        self.add(2, "TYPE", type_)
        if date is not None:
            self.lines.append(f"2 DATE {format_gedcom_date(date)}")
        if place:
            self.add(2, "PLAC", place)
        self.lines.append(f"2 {FIELD_TAG} {field_}")


def _spouse_roles(family: Family, sex_of: dict[int, str]) -> tuple[int | None, int | None]:
    """GEDCOM unterscheidet HUSB/WIFE – Zuordnung über das Geschlecht."""
    husband, wife = family.partner1_id, family.partner2_id
    if sex_of.get(husband) == "F" or sex_of.get(wife) == "M":
        husband, wife = wife, husband
    return husband, wife


def build_gedcom(
    persons: list[Person],
    families: list[Family],
    *,
    version: str = "5.5.1",
    photos: Collection[str] | None = None,
    anonymize_living: bool = False,
    today: date | None = None,
) -> GedcomExport:
    """GEDCOM-Text samt Liste der verwiesenen Fotos. photos: vorhandene Fotodateien."""
    if version not in VERSIONS:
        raise ValueError(f"Unbekannte GEDCOM-Version: {version}")
    seven = version == "7.0"

    spouse_in: dict[int, list[int]] = defaultdict(list)
    child_in: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for family in families:
        for partner_id in (family.partner1_id, family.partner2_id):
            if partner_id is not None:
                spouse_in[partner_id].append(family.id)
        for link in family.children:
            child_in[link.child_id].append((family.id, link.relation))
    sex_of = {p.id: p.sex for p in persons}

    living: set[int] = set()
    if anonymize_living:
        reference = today or date.today()
        living = {p.id for p in persons if is_living(p, reference)}

    writer = _Writer(seven=seven, photos=frozenset(photos or ()))
    writer.lines += HEADER_7 if seven else HEADER_551
    for person in persons:
        if person.id in living:
            writer.living_person(person, spouse_in, child_in)
        else:
            writer.person(person, spouse_in, child_in)
    for family in families:
        hide = family.partner1_id in living or family.partner2_id in living
        writer.family(family, sex_of, hide_details=hide)
    writer.lines += writer.media
    writer.lines += FOOTER_7 if seven else FOOTER_551
    lines = writer.lines if seven else [part for line in writer.lines for part in _wrap(line)]
    return GedcomExport(text="\n".join(lines) + "\n", photos=writer.used)


def export_gedcom(
    persons: list[Person],
    families: list[Family],
    *,
    version: str = "5.5.1",
    photos: Collection[str] | None = None,
    anonymize_living: bool = False,
    today: date | None = None,
) -> str:
    """Nur der GEDCOM-Text (siehe build_gedcom)."""
    return build_gedcom(
        persons,
        families,
        version=version,
        photos=photos,
        anonymize_living=anonymize_living,
        today=today,
    ).text


def _wrap(line: str) -> list[str]:
    """Bricht eine zu lange Zeile per CONC um (nur 5.5.1). Fortsetzung eines NOTE (Ebene n)
    steht auf Ebene n+1, Fortsetzung einer CONT/CONC-Zeile auf derselben Ebene. Nie an einem
    Leerzeichen trennen – manche Programme schneiden Leerzeichen am Zeilenende ab."""
    if len(line) <= MAX_LINE:
        return [line]
    level, tag, value = line.split(" ", 2)
    cont_level = int(level) if tag in ("CONT", "CONC") else int(level) + 1
    chunks: list[str] = []
    while len(value) > CHUNK:
        cut = CHUNK
        while cut > 1 and (value[cut - 1] == " " or value[cut] == " "):
            cut -= 1
        chunks.append(value[:cut])
        value = value[cut:]
    chunks.append(value)
    return [f"{level} {tag} {chunks[0]}"] + [f"{cont_level} CONC {c}" for c in chunks[1:]]

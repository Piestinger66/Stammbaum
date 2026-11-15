"""Export im Format GEDCOM 5.5.1.

Bewusst in Kauf genommene Grenzen von 5.5.1:
- Geschlecht "divers" (X) existiert nicht → wird als U (unbekannt) exportiert.
- Nicht-eheliche Partnerschaften haben kein eigenes Ereignis → kein MARR/DIV, sondern
  "1 EVEN" mit "2 TYPE Partnerschaft"/"Trennung" (bei Art unbekannt "Verbindung"/"Trennung").
- Gleichgeschlechtliche Paare: HUSB/WIFE folgen der Reihenfolge Partner 1/2.

Eigene Kennzeichen für die verlustfreie Rundreise Export → Import (Plan 12). Andere Programme
übergehen Unterstrich-Tags still:
- "2 _SB_SEX X" unter "1 SEX U" für divers,
- "1 _SB_KIND partnership" an Familien, die Partnerschaft (keine Ehe) sind,
- "1 DEAT Y" (Standard) für "verstorben" ohne Datum und Ort,
- "2 _SB_FIELD start|end" unter diesen EVEN – Beginn/Ende einer Familie ohne Ehe.
Zeilen über 255 Zeichen werden per CONC umbrochen (Grenze des Standards).

Datenschutz-Filter (Plan 9): Mit anonymize_living werden Lebende (siehe domain/living.py) zu
Platzhaltern "Lebend /Nachname/" – nur Geschlecht und Verknüpfungen bleiben, damit der Baum im
Zielprogramm zusammenhängt. Familien mit lebendem Partner verlieren Heirats-/Scheidungsdaten.
"""

from collections import defaultdict
from datetime import date

from stammbaum.db.models import Family, Person
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.domain.living import is_living
from stammbaum.services.gedcom_dates import format_gedcom_date
from stammbaum.services.photos import crop_of, is_valid_photo_name

SEX = {"M": "M", "F": "F", "X": "U", "U": "U"}
# "birth" ist der Standard und wird nicht geschrieben.
PEDIGREE = {"adopted": "adopted", "foster": "foster"}

HEADER = [
    "0 HEAD",
    "1 SOUR STAMMBAUM",
    "2 NAME Stammbaum",
    "1 SUBM @U1@",
    "1 GEDC",
    "2 VERS 5.5.1",
    "2 FORM LINEAGE-LINKED",
    "1 CHAR UTF-8",
]
FOOTER = ["0 @U1@ SUBM", "1 NAME Stammbaum", "0 TRLR"]
LIVING_NAME = "Lebend"
# Eigene Kennzeichen (Plan 12) – der Import liest sie wieder.
SEX_TAG = "_SB_SEX"
KIND_TAG = "_SB_KIND"
FIELD_TAG = "_SB_FIELD"
MAX_LINE = 255
CHUNK = 200  # Wert je Zeile beim Umbrechen – lässt Platz für Ebene und Tag


def _escape(text: str) -> str:
    """In GEDCOM-Werten muss '@' verdoppelt werden."""
    return text.replace("@", "@@")


def _person_ref(person_id: int) -> str:
    return f"@I{person_id}@"


def _family_ref(family_id: int) -> str:
    return f"@F{family_id}@"


def _event(lines: list[str], tag: str, date: FuzzyDate | None, place: str | None) -> None:
    if date is None and not place:
        return
    lines.append(f"1 {tag}")
    if date is not None:
        lines.append(f"2 DATE {format_gedcom_date(date)}")
    if place:
        lines.append(f"2 PLAC {_escape(place)}")


def _note(lines: list[str], text: str) -> None:
    first, *rest = text.replace("\r\n", "\n").split("\n")
    lines.append(f"1 NOTE {_escape(first)}".rstrip())
    for line in rest:
        lines.append(f"2 CONT {_escape(line)}".rstrip())


def _person(
    lines: list[str],
    person: Person,
    spouse_in: dict[int, list[int]],
    child_in: dict[int, list[tuple[int, str]]],
) -> None:
    given = _escape(person.given_names or "")
    surname = _escape(person.surname or "")
    lines.append(f"0 {_person_ref(person.id)} INDI")
    lines.append("1 NAME " + f"{given} /{surname}/".strip())
    if given:
        lines.append(f"2 GIVN {given}")
    if surname:
        lines.append(f"2 SURN {surname}")
    if person.title:
        lines.append(f"2 NPFX {_escape(person.title)}")
    if person.birth_name:
        lines.append("1 NAME " + f"{given} /{_escape(person.birth_name)}/".strip())
        lines.append("2 TYPE birth")
    _sex(lines, person.sex)
    _event(lines, "BIRT", person.birth_date, person.birth_place)
    _event(lines, "DEAT", person.death_date, person.death_place)
    if person.deceased and person.death_date is None and not person.death_place:
        lines.append("1 DEAT Y")
    if person.occupation:
        lines.append(f"1 OCCU {_escape(person.occupation)}")
    if person.notes:
        _note(lines, person.notes)
    if is_valid_photo_name(person.photo_path):
        # Relativer Pfad wie im ZIP der Sicherung (photos/…). 5.5.1 kennt "png"/"webp" nicht
        # offiziell als FORM; gängige Programme lesen sie trotzdem.
        lines += ["1 OBJE", f"2 FILE photos/{person.photo_path}"]
        lines.append(f"3 FORM {person.photo_path.rsplit('.', 1)[1]}")
        if (crop := crop_of(person)) is not None:
            # Bildausschnitt fürs Vorschaubild – eigene Angabe, 5.5.1 kennt keinen (Plan 14)
            lines.append(f"2 _SB_CROP {crop.left} {crop.top} {crop.size}")
    _links(lines, person.id, spouse_in, child_in)


def _links(
    lines: list[str],
    person_id: int,
    spouse_in: dict[int, list[int]],
    child_in: dict[int, list[tuple[int, str]]],
) -> None:
    for family_id in spouse_in.get(person_id, []):
        lines.append(f"1 FAMS {_family_ref(family_id)}")
    for family_id, relation in child_in.get(person_id, []):
        lines.append(f"1 FAMC {_family_ref(family_id)}")
        if relation in PEDIGREE:
            lines.append(f"2 PEDI {PEDIGREE[relation]}")


def _living_person(
    lines: list[str],
    person: Person,
    spouse_in: dict[int, list[int]],
    child_in: dict[int, list[tuple[int, str]]],
) -> None:
    """Platzhalter für eine lebende Person: nur Nachname, Geschlecht und Verknüpfungen."""
    surname = _escape(person.surname or "")
    lines.append(f"0 {_person_ref(person.id)} INDI")
    lines.append(f"1 NAME {LIVING_NAME} /{surname}/")
    if surname:
        lines.append(f"2 SURN {surname}")
    _sex(lines, person.sex)
    _links(lines, person.id, spouse_in, child_in)


def _sex(lines: list[str], sex: str) -> None:
    lines.append(f"1 SEX {SEX.get(sex, 'U')}")
    if sex == "X":
        lines.append(f"2 {SEX_TAG} X")


def _spouse_roles(family: Family, sex_of: dict[int, str]) -> tuple[int | None, int | None]:
    """GEDCOM 5.5.1 unterscheidet HUSB/WIFE – Zuordnung über das Geschlecht."""
    husband, wife = family.partner1_id, family.partner2_id
    if sex_of.get(husband) == "F" or sex_of.get(wife) == "M":
        husband, wife = wife, husband
    return husband, wife


def _family(
    lines: list[str], family: Family, sex_of: dict[int, str], hide_details: bool = False
) -> None:
    lines.append(f"0 {_family_ref(family.id)} FAM")
    husband, wife = _spouse_roles(family, sex_of)
    if husband is not None:
        lines.append(f"1 HUSB {_person_ref(husband)}")
    if wife is not None:
        lines.append(f"1 WIFE {_person_ref(wife)}")
    for link in family.children:
        lines.append(f"1 CHIL {_person_ref(link.child_id)}")
    if family.kind == "partnership":
        lines.append(f"1 {KIND_TAG} partnership")
    if family.kind == "marriage":
        if hide_details:
            lines.append("1 MARR Y")  # Ehe erkennbar, aber ohne Datum/Ort eines Lebenden
            return
        if family.marriage_date is None and not family.marriage_place:
            lines.append("1 MARR Y")  # Ehe ist bekannt, Details nicht
        else:
            _event(lines, "MARR", family.marriage_date, family.marriage_place)
        _event(lines, "DIV", family.end_date, None)
    elif not hide_details:
        start = "Partnerschaft" if family.kind == "partnership" else "Verbindung"
        _typed_event(lines, start, "start", family.marriage_date, family.marriage_place)
        _typed_event(lines, "Trennung", "end", family.end_date, None)


def _typed_event(
    lines: list[str], type_: str, field: str, date: FuzzyDate | None, place: str | None
) -> None:
    """Beginn/Ende einer Familie ohne Ehe: Standard-EVEN (lesbar für andere Programme) mit
    eigenem Kennzeichen, in welches Feld der Import es zurückschreibt."""
    if date is None and not place:
        return
    lines += ["1 EVEN", f"2 TYPE {type_}"]
    if date is not None:
        lines.append(f"2 DATE {format_gedcom_date(date)}")
    if place:
        lines.append(f"2 PLAC {_escape(place)}")
    lines.append(f"2 {FIELD_TAG} {field}")


def export_gedcom(
    persons: list[Person],
    families: list[Family],
    *,
    anonymize_living: bool = False,
    today: date | None = None,
) -> str:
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

    lines = list(HEADER)
    for person in persons:
        write = _living_person if person.id in living else _person
        write(lines, person, spouse_in, child_in)
    for family in families:
        hide = family.partner1_id in living or family.partner2_id in living
        _family(lines, family, sex_of, hide_details=hide)
    lines += FOOTER
    return "\n".join(wrapped for line in lines for wrapped in _wrap(line)) + "\n"


def _wrap(line: str) -> list[str]:
    """Bricht eine zu lange Zeile per CONC um. Fortsetzung eines NOTE (Ebene n) steht auf
    Ebene n+1, Fortsetzung einer CONT/CONC-Zeile auf derselben Ebene. Nie an einem Leerzeichen
    trennen – manche Programme schneiden Leerzeichen am Zeilenende ab."""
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

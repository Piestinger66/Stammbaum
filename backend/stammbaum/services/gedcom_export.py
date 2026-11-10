"""Export im Format GEDCOM 5.5.1.

Bewusst in Kauf genommene Grenzen von 5.5.1:
- Geschlecht "divers" (X) existiert nicht → wird als U (unbekannt) exportiert.
- Nicht-eheliche Partnerschaften haben kein eigenes Ereignis → kein MARR/DIV.
- Gleichgeschlechtliche Paare: HUSB/WIFE folgen der Reihenfolge Partner 1/2.
- Sehr lange Zeilen (> 255 Zeichen) werden noch nicht per CONC umbrochen.
"""

from collections import defaultdict

from stammbaum.db.models import Family, Person
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.services.gedcom_dates import format_gedcom_date
from stammbaum.services.photos import is_valid_photo_name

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
    lines.append(f"1 SEX {SEX.get(person.sex, 'U')}")
    _event(lines, "BIRT", person.birth_date, person.birth_place)
    _event(lines, "DEAT", person.death_date, person.death_place)
    if person.occupation:
        lines.append(f"1 OCCU {_escape(person.occupation)}")
    if person.notes:
        _note(lines, person.notes)
    if is_valid_photo_name(person.photo_path):
        # Relativer Pfad wie im ZIP der Sicherung (photos/…). 5.5.1 kennt "png"/"webp" nicht
        # offiziell als FORM; gängige Programme lesen sie trotzdem.
        lines += ["1 OBJE", f"2 FILE photos/{person.photo_path}"]
        lines.append(f"3 FORM {person.photo_path.rsplit('.', 1)[1]}")
    for family_id in spouse_in.get(person.id, []):
        lines.append(f"1 FAMS {_family_ref(family_id)}")
    for family_id, relation in child_in.get(person.id, []):
        lines.append(f"1 FAMC {_family_ref(family_id)}")
        if relation in PEDIGREE:
            lines.append(f"2 PEDI {PEDIGREE[relation]}")


def _spouse_roles(family: Family, sex_of: dict[int, str]) -> tuple[int | None, int | None]:
    """GEDCOM 5.5.1 unterscheidet HUSB/WIFE – Zuordnung über das Geschlecht."""
    husband, wife = family.partner1_id, family.partner2_id
    if sex_of.get(husband) == "F" or sex_of.get(wife) == "M":
        husband, wife = wife, husband
    return husband, wife


def _family(lines: list[str], family: Family, sex_of: dict[int, str]) -> None:
    lines.append(f"0 {_family_ref(family.id)} FAM")
    husband, wife = _spouse_roles(family, sex_of)
    if husband is not None:
        lines.append(f"1 HUSB {_person_ref(husband)}")
    if wife is not None:
        lines.append(f"1 WIFE {_person_ref(wife)}")
    for link in family.children:
        lines.append(f"1 CHIL {_person_ref(link.child_id)}")
    if family.kind == "marriage":
        if family.marriage_date is None and not family.marriage_place:
            lines.append("1 MARR Y")  # Ehe ist bekannt, Details nicht
        else:
            _event(lines, "MARR", family.marriage_date, family.marriage_place)
        _event(lines, "DIV", family.end_date, None)


def export_gedcom(persons: list[Person], families: list[Family]) -> str:
    spouse_in: dict[int, list[int]] = defaultdict(list)
    child_in: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for family in families:
        for partner_id in (family.partner1_id, family.partner2_id):
            if partner_id is not None:
                spouse_in[partner_id].append(family.id)
        for link in family.children:
            child_in[link.child_id].append((family.id, link.relation))
    sex_of = {p.id: p.sex for p in persons}

    lines = list(HEADER)
    for person in persons:
        _person(lines, person, spouse_in, child_in)
    for family in families:
        _family(lines, family, sex_of)
    lines += FOOTER
    return "\n".join(lines) + "\n"

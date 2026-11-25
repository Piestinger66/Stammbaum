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
- "2 _SB_CROP links oben Größe" am Foto (nur 5.5.1 – 7.0 hat CROP),
- "3 _SB_PARISH <Kirchengemeinde>" am Ort (Plan 19).
5.5.1: Zeilen über 255 Zeichen werden per CONC umbrochen, "@" wird überall verdoppelt.
7.0: keine Längengrenze und kein CONC; "@" nur am Anfang eines Werts verdoppelt; Fotos als
eigene OBJE-Datensätze mit Medientyp; Aufzählungswerte groß (PEDI ADOPTED, TYPE BIRTH).

Fotos (Plan 16): Verweise nur für Dateien, die der Aufrufer in `photos` nennt (sie liegen
wirklich vor und kommen mit ins Archiv). Ohne `photos` gibt es keine Verweise – sonst zeigten
sie ins Leere.

Quellen und Belege (Plan 18): Quellen als SOUR-Datensätze (TITL, AUTH, NOTE, REPO + CALN; Archive
als REPO-Datensätze), Belege als "SOUR @S..@" + PAGE + NOTE unter der belegten Angabe (NAME, BIRT,
DEAT, OCCU, MARR/DIV bzw. die EVEN einer Partnerschaft) oder – "allgemein" – am Datensatz. Fehlt
die Angabe in der Datei (z. B. Beruf-Beleg ohne Beruf), steht der Beleg am Datensatz mit
"2 _SB_FACT <angabe>". Link der Quelle als "1 _SB_URL" (weder 5.5.1 noch 7.0 haben dafür ein Feld
in der Quelle). Scans wie Fotos nur, wenn ihre Dateien in `photos` stehen.

Orte (Plan 19): an jedem PLAC Koordinaten als "3 MAP / 4 LATI N48.21 / 4 LONG E13.49" (in 5.5.1
und 7.0 gleich), Kirchengemeinde als lesbare "3 NOTE Kirchengemeinde: …" plus "3 _SB_PARISH …",
die Notiz des Orts als "3 NOTE". GEDCOM kennt keine Ortsdatensätze – die Angaben stehen deshalb
bei jeder Verwendung des Orts.

Rechercheaufgaben (Plan 20): je Aufgabe einer Person "1 _SB_TASK <was ist zu tun>" am INDI, eine
allgemeine Aufgabe als eigener Datensatz "0 @T1@ _SB_TASK <was ist zu tun>"; darunter jeweils
"_SB_PRIO high|low" (normal entfällt), "_SB_DONE <JJJJ-MM-TT>" bzw. "_SB_DONE Y" (nur erledigt),
"_SB_WHERE <wo suchen>" und "NOTE". In 5.5.1 und 7.0 gleich; andere Programme übergehen alles.

Datenschutz-Filter (Plan 9): Mit anonymize_living werden Lebende (siehe domain/living.py) zu
Platzhaltern "Lebend /Nachname/" – nur Geschlecht und Verknüpfungen bleiben, damit der Baum im
Zielprogramm zusammenhängt. Kein Foto. Familien mit lebendem Partner verlieren
Heirats-/Scheidungsdaten. Belege von Lebenden und solchen Familien bleiben ganz draußen, ebenso
Rechercheaufgaben von Lebenden und alle allgemeinen Aufgaben (Freitext könnte Lebende nennen).
"""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from stammbaum.db.models import Citation, Family, Person, Place, ResearchTask, Source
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
FACT_TAG = "_SB_FACT"  # Plan 18: Beleg am Datensatz gehört eigentlich zu dieser Angabe
URL_TAG = "_SB_URL"  # Plan 18: Link einer Quelle
PARISH_TAG = "_SB_PARISH"  # Plan 19: Kirchengemeinde eines Orts
PARISH_NOTE = "Kirchengemeinde: "  # lesbare Fassung für andere Programme (Import überspringt sie)
TASK_TAG = "_SB_TASK"  # Plan 20: Rechercheaufgabe
PRIO_TAG = "_SB_PRIO"
DONE_TAG = "_SB_DONE"
WHERE_TAG = "_SB_WHERE"


def format_coordinate(value: float, positive: str, negative: str) -> str:
    """48.2107 → "N48.2107", -13.5 → "W13.5" (GEDCOM: Himmelsrichtung + Dezimalgrad)."""
    digits = f"{abs(value):.6f}".rstrip("0").rstrip(".")
    return f"{positive if value >= 0 else negative}{digits}"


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


def _scan_ref(scan_id: int) -> str:
    return f"@OS{scan_id}@"


def _source_ref(source_id: int) -> str:
    return f"@S{source_id}@"


def _task_ref(task_id: int) -> str:
    return f"@T{task_id}@"


# Belege je Besitzer: ("person"|"family", id) → Angabe → Belege
CiteMap = dict[tuple[str, int], dict[str, list[Citation]]]


@dataclass
class _Writer:
    """Sammelt die Zeilen; kennt die Unterschiede zwischen 5.5.1 und 7.0."""

    seven: bool
    photos: Collection[str]
    lines: list[str] = field(default_factory=list)
    media: list[str] = field(default_factory=list)  # 7.0: OBJE-Datensätze, am Ende geschrieben
    used: list[str] = field(default_factory=list)
    cites: CiteMap = field(default_factory=dict)
    tasks: dict[int, list[ResearchTask]] = field(default_factory=dict)  # Person → Aufgaben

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

    def event(self, tag: str, date: FuzzyDate | None, place: Place | None) -> bool:
        """Schreibt das Ereignis, wenn es Datum oder Ort hat; liefert, ob es geschrieben wurde."""
        if date is None and place is None:
            return False
        self.lines.append(f"1 {tag}")
        if date is not None:
            self.lines.append(f"2 DATE {format_gedcom_date(date)}")
        if place is not None:
            self.place(2, place)
        return True

    def place(self, level: int, place: Place) -> None:
        """PLAC mit Koordinaten, Kirchengemeinde und Notiz des Orts (Plan 19)."""
        self.add(level, "PLAC", place.name)
        if place.latitude is not None and place.longitude is not None:
            self.lines.append(f"{level + 1} MAP")
            self.lines.append(f"{level + 2} LATI {format_coordinate(place.latitude, 'N', 'S')}")
            self.lines.append(f"{level + 2} LONG {format_coordinate(place.longitude, 'E', 'W')}")
        if place.parish:
            self.note(PARISH_NOTE + place.parish, level + 1)
            self.add(level + 1, PARISH_TAG, place.parish)
        if place.note:
            self.note(place.note, level + 1)

    def note(self, text: str, level: int = 1) -> None:
        first, *rest = text.replace("\r\n", "\n").split("\n")
        self.add(level, "NOTE", first)
        for line in rest:
            self.add(level + 1, "CONT", line)

    # --- Belege (Plan 18) -------------------------------------------------------------------

    def citation(self, level: int, citation: Citation, fact: str | None = None) -> None:
        """Ein Beleg; `fact` = eigenes Kennzeichen, wenn er am Datensatz statt an der Angabe
        steht (die Angabe fehlt in der Datei)."""
        self.lines.append(f"{level} SOUR {_source_ref(citation.source_id)}")
        if fact is not None:
            self.lines.append(f"{level + 1} {FACT_TAG} {fact}")
        if citation.page:
            self.add(level + 1, "PAGE", citation.page)
        if citation.note:
            self.note(citation.note, level + 1)
        for image in citation.images:
            self.scan(level + 1, image.id, image.file)

    def scan(self, level: int, scan_id: int, name: str) -> None:
        if name not in self.photos:
            return
        self.used.append(name)
        extension = name.rsplit(".", 1)[1]
        if self.seven:
            ref = _scan_ref(scan_id)
            self.lines.append(f"{level} OBJE {ref}")
            self.media += [
                f"0 {ref} OBJE",
                f"1 FILE {PHOTO_DIR}/{name}",
                f"2 FORM {MEDIA_TYPES[extension]}",
            ]
        else:
            self.lines += [
                f"{level} OBJE",
                f"{level + 1} FILE {PHOTO_DIR}/{name}",
                f"{level + 2} FORM {extension}",
            ]

    def cites_of(self, kind: str, owner_id: int) -> dict[str, list[Citation]]:
        return self.cites.get((kind, owner_id), {})

    def cite_at(self, level: int, citations: list[Citation]) -> None:
        for citation in citations:
            self.citation(level, citation)

    def cite_record(self, by_fact: dict[str, list[Citation]], missing: list[str]) -> None:
        """Belege am Datensatz: „allgemein“ und die, deren Angabe in der Datei fehlt."""
        self.cite_at(1, by_fact.get("general", []))
        for fact in missing:
            for citation in by_fact.get(fact, []):
                self.citation(1, citation, fact)

    def source(self, source: Source, repo_ref: str | None) -> None:
        self.lines.append(f"0 {_source_ref(source.id)} SOUR")
        self.add(1, "TITL", source.title)
        if source.author:
            self.add(1, "AUTH", source.author)
        if repo_ref is not None or source.call_number:
            # Signatur ohne Archiv: 5.5.1 erlaubt REPO ohne Verweis, 7.0 verlangt @VOID@.
            target = repo_ref or ("@VOID@" if self.seven else "")
            self.lines.append(f"1 REPO {target}".rstrip())
            if source.call_number:
                self.add(2, "CALN", source.call_number)
        if source.url:
            self.add(1, URL_TAG, source.url)
        if source.note:
            self.note(source.note)

    # --- Rechercheaufgaben (Plan 20) ----------------------------------------------------------

    def task(self, level: int, task: ResearchTask) -> None:
        """Aufgabe einer Person (level 1) oder allgemeine Aufgabe als Datensatz (level 0)."""
        if level == 0:
            self.lines.append(f"0 {_task_ref(task.id)} {TASK_TAG} {self.esc(task.title)}")
        else:
            self.add(level, TASK_TAG, task.title)
        if task.priority in ("high", "low"):
            self.lines.append(f"{level + 1} {PRIO_TAG} {task.priority}")
        if task.done:
            done = task.done_at.isoformat() if task.done_at is not None else "Y"
            self.lines.append(f"{level + 1} {DONE_TAG} {done}")
        if task.location:
            self.add(level + 1, WHERE_TAG, task.location)
        if task.note:
            self.note(task.note, level + 1)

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
        cites = self.cites_of("person", person.id)
        missing: list[str] = []  # Angaben mit Beleg, die in der Datei nicht vorkommen
        self.lines.append(f"0 {_person_ref(person.id)} INDI")
        self.name(given, surname)
        if given:
            self.add(2, "GIVN", given)
        if surname:
            self.add(2, "SURN", surname)
        if person.title:
            self.add(2, "NPFX", person.title)
        self.cite_at(2, cites.get("name", []))
        if person.birth_name:
            self.name(given, person.birth_name)
            self.lines.append(f"2 TYPE {self.enum('birth')}")
        self.sex(person.sex)
        if self.event("BIRT", person.birth_date, person.birth_place_ref):
            self.cite_at(2, cites.get("birth", []))
        else:
            missing.append("birth")
        death = self.event("DEAT", person.death_date, person.death_place_ref)
        if not death and person.deceased:
            self.lines.append("1 DEAT Y")
            death = True
        if death:
            self.cite_at(2, cites.get("death", []))
        else:
            missing.append("death")
        if person.occupation:
            self.add(1, "OCCU", person.occupation)
            self.cite_at(2, cites.get("occupation", []))
        else:
            missing.append("occupation")
        if person.notes:
            self.note(person.notes)
        self.cite_record(cites, missing)
        for task in self.tasks.get(person.id, []):
            self.task(1, task)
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
        if hide_details:
            if family.kind == "marriage":
                self.lines.append("1 MARR Y")  # Ehe erkennbar, aber ohne Datum/Ort eines Lebenden
            return  # auch keine Belege
        cites = self.cites_of("family", family.id)
        missing: list[str] = []
        if family.kind == "marriage":
            if not self.event("MARR", family.marriage_date, family.marriage_place_ref):
                self.lines.append("1 MARR Y")  # Ehe ist bekannt, Details nicht
            self.cite_at(2, cites.get("marriage", []))
            ended = self.event("DIV", family.end_date, None)
        else:
            start = "Partnerschaft" if family.kind == "partnership" else "Verbindung"
            if self.typed_event(start, "start", family.marriage_date, family.marriage_place_ref):
                self.cite_at(2, cites.get("marriage", []))
            else:
                missing.append("marriage")
            ended = self.typed_event("Trennung", "end", family.end_date, None)
        if ended:
            self.cite_at(2, cites.get("end", []))
        else:
            missing.append("end")
        self.cite_record(cites, missing)

    def typed_event(
        self, type_: str, field_: str, date: FuzzyDate | None, place: Place | None
    ) -> bool:
        """Beginn/Ende einer Familie ohne Ehe: Standard-EVEN (lesbar für andere Programme) mit
        eigenem Kennzeichen, in welches Feld der Import es zurückschreibt."""
        if date is None and place is None:
            return False
        self.lines.append("1 EVEN")
        self.add(2, "TYPE", type_)
        if date is not None:
            self.lines.append(f"2 DATE {format_gedcom_date(date)}")
        if place is not None:
            self.place(2, place)
        self.lines.append(f"2 {FIELD_TAG} {field_}")
        return True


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
    sources: Collection[Source] = (),
    citations: Collection[Citation] = (),
    tasks: Collection[ResearchTask] = (),
) -> GedcomExport:
    """GEDCOM-Text samt Liste der verwiesenen Fotos und Scans. photos: vorhandene Dateien."""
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

    hidden = {f.id for f in families if f.partner1_id in living or f.partner2_id in living}
    cites: CiteMap = defaultdict(lambda: defaultdict(list))
    cited: set[int] = set()  # Quellen, auf die ein exportierter Beleg verweist
    for citation in sorted(citations, key=lambda c: (c.position, c.id)):
        if citation.person_id is not None and citation.person_id not in living:
            key = ("person", citation.person_id)
        elif citation.family_id is not None and citation.family_id not in hidden:
            key = ("family", citation.family_id)
        else:
            continue
        cites[key][citation.fact].append(citation)
        cited.add(citation.source_id)
    if anonymize_living:
        # Datenschutz: Schon ein Quellentitel („Geburtsurkunde Lena …“) kann Lebende verraten –
        # mit Filter nur Quellen, die ein exportierter Beleg braucht (samt deren Archiven).
        sources = [s for s in sources if s.id in cited]

    # Aufgaben in der gelieferten Reihenfolge (wie in der App sortiert); Datenschutz siehe oben
    person_tasks: dict[int, list[ResearchTask]] = defaultdict(list)
    general_tasks: list[ResearchTask] = []
    for task in tasks:
        if task.person_id is None:
            if not anonymize_living:
                general_tasks.append(task)
        elif task.person_id not in living:
            person_tasks[task.person_id].append(task)

    writer = _Writer(seven=seven, photos=frozenset(photos or ()), cites=cites, tasks=person_tasks)
    writer.lines += HEADER_7 if seven else HEADER_551
    for person in persons:
        if person.id in living:
            writer.living_person(person, spouse_in, child_in)
        else:
            writer.person(person, spouse_in, child_in)
    for family in families:
        hide = family.partner1_id in living or family.partner2_id in living
        writer.family(family, sex_of, hide_details=hide)
    repositories: dict[str, str] = {}  # Archivname → @R..@
    for source in sources:
        repo_ref = None
        if source.repository:
            repo_ref = repositories.setdefault(source.repository, f"@R{len(repositories) + 1}@")
        writer.source(source, repo_ref)
    for name, ref in repositories.items():
        writer.lines.append(f"0 {ref} REPO")
        writer.add(1, "NAME", name)
    for task in general_tasks:
        writer.task(0, task)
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
    sources: Collection[Source] = (),
    citations: Collection[Citation] = (),
    tasks: Collection[ResearchTask] = (),
) -> str:
    """Nur der GEDCOM-Text (siehe build_gedcom)."""
    return build_gedcom(
        persons,
        families,
        version=version,
        photos=photos,
        anonymize_living=anonymize_living,
        today=today,
        sources=sources,
        citations=citations,
        tasks=tasks,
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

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
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.domain.rules import would_create_cycle
from stammbaum.services.gedcom_dates import format_german_date, parse_gedcom_date
from stammbaum.services.gedcom_read import GedcomFile, Node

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
}  # fmt: skip
# Angaben innerhalb eines Ereignisses (neben DATE/PLAC)
DETAILS = {"AGE": "Alter", "CAUS": "Ursache", "AGNC": "Stelle", "ADDR": "Adresse", "TYPE": "Art"}
# Technisches ohne Wert für Menschen – wird still übergangen.
IGNORED = {
    "CHAN", "CREA", "RIN", "RFN", "AFN", "REFN", "UID", "_UID", "SUBM", "ANCI", "DESI",
    "_FLGS", "_PRIM", "_UPD",
}  # fmt: skip
BIRTH_TYPES = {"birth", "maiden"}
RELATIONS = {"adopted": "adopted", "foster": "foster"}
SEX_VALUES = {"M": "M", "F": "F", "X": "X"}
LINK_NOTES = {"FAMC": "Anmerkung zu den Eltern", "FAMS": "Anmerkung zur Partnerschaft"}
KIND_TAG = "_SB_KIND"  # wie gedcom_export
SEX_TAG = "_SB_SEX"
FIELD_TAG = "_SB_FIELD"
_POINTER = re.compile(r"^@[^@\s]+@$")


@dataclass
class ImportReport:
    encoding: str
    source: str | None = None
    persons: int = 0
    families: int = 0
    in_notes: Counter[str] = field(default_factory=Counter)  # Art → Anzahl Zeilen
    dates: list[str] = field(default_factory=list)  # unlesbare Daten (stehen in Anmerkungen)
    not_imported: list[str] = field(default_factory=list)  # z. B. Fotos
    problems: list[str] = field(default_factory=list)  # Fehler in der Datei


@dataclass
class _Draft:
    """Person im Aufbau – Anmerkungen werden erst am Ende zusammengesetzt."""

    person: Person
    texts: list[str] = field(default_factory=list)  # NOTE-Einträge
    lines: list[str] = field(default_factory=list)  # übernommene Angaben ohne eigenes Feld


@dataclass
class _FamilyDraft:
    xref: str
    record: Node
    partners: list[str | None] = field(default_factory=lambda: [None, None])
    children: list[str] = field(default_factory=list)
    relations: dict[str, str] = field(default_factory=dict)


def _clean(text: str) -> str:
    return " ".join(text.split())


def _is_pointer(value: str) -> bool:
    return bool(_POINTER.match(value))


def _plain(value: str) -> str:
    """Wert ohne Zeiger und ohne "Y" (= Ereignis fand statt, Details unbekannt)."""
    return "" if _is_pointer(value) or value.strip().upper() == "Y" else value.strip()


# HTML in Notizen (MyHeritage u. a.): nur umwandeln, wenn wirklich Tags darin stehen.
_HTML_TAG = re.compile(
    r"</?(?:p|br|div|span|b|i|u|em|strong|font|a|li|ul|ol|h[1-6])\b[^>]*>", re.IGNORECASE
)


def _html_to_text(text: str) -> str:
    """HTML-Notiz → lesbarer Text: Absätze und Zeilenumbrüche bleiben, Tags und &nbsp; nicht."""
    if not _HTML_TAG.search(text):
        return text
    text = text.replace("\n", " ")  # Zeilenumbrüche im Quelltext bedeuten in HTML nichts
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</(?:p|div|li|h[1-6])>|<(?:p|div|h[1-6])\b[^>]*>", "\n\n", text, flags=re.I)
    text = re.sub(r"<li\b[^>]*>", "\n- ", text, flags=re.IGNORECASE)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _full_name(given: str, surname: str) -> str:
    return " ".join(part for part in (given, surname) if part)


class _Importer:
    def __init__(self, session: Session, file: GedcomFile) -> None:
        self.session = session
        self.file = file
        self.report = ImportReport(encoding=file.encoding, problems=list(file.problems))
        self.drafts: dict[str, _Draft] = {}
        self.families: list[_FamilyDraft] = []

    # --- Hilfen für Texte --------------------------------------------------------------------

    def _note_text(self, node: Node, owner: str) -> str:
        if _is_pointer(node.value):
            record = self.file.by_xref.get(node.value)
            if record is None:
                self.report.problems.append(f"{owner}: Anmerkung {node.value} fehlt in der Datei.")
                return ""
            return _html_to_text(record.value.strip())
        return _html_to_text(node.value.strip())

    def _source_text(self, node: Node, owner: str) -> str:
        if _is_pointer(node.value):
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

    def _photo(self, node: Node, owner: str) -> None:
        record = self.file.by_xref.get(node.value) if _is_pointer(node.value) else node
        file_name = record.value_of("FILE") if record is not None else None
        self.report.not_imported.append(
            f"{owner}: Datei „{file_name}“" if file_name else f"{owner}: Datei (ohne Namen)"
        )

    def _date_text(self, node: Node) -> tuple[FuzzyDate | None, str]:
        """Datum eines Ereignisses: (gelesen, Text für Anmerkungen)."""
        raw = (node.value_of("DATE") or "").strip()
        if not raw:
            return None, ""
        parsed = parse_gedcom_date(raw)
        return parsed, format_german_date(parsed) if parsed else raw

    def _details(self, node: Node, owner: str, *, skip_type: bool = False) -> list[str]:
        """Angaben eines Ereignisses außer Datum und Ort, in Dateireihenfolge."""
        out: list[str] = []
        for child in node.children:
            if child.tag in ("DATE", "PLAC") or (skip_type and child.tag == "TYPE"):
                continue
            if child.tag == "NOTE":
                text = self._note_text(child, owner)
                out.append(f"Anmerkung: {text}" if text else "")
            elif child.tag == "SOUR":
                text = self._source_text(child, owner)
                out.append(f"Quelle: {text}" if text else "")
            elif child.tag == "OBJE":
                self._photo(child, owner)
            elif child.tag in DETAILS and child.value.strip():
                out.append(f"{DETAILS[child.tag]}: {_clean(child.value.replace(chr(10), ', '))}")
        return [part for part in out if part]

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
            nick = node.value_of("NICK")
            if nick:
                self._line(draft, "Rufname", f"Rufname: {_clean(nick)}")
        owner = self._owner(draft)
        for node in names:
            for child in node.children:
                if child.tag == "NOTE" and (text := self._note_text(child, owner)):
                    self._line(draft, "Anmerkung zum Namen", f"Anmerkung zum Namen: {text}")
                elif child.tag == "SOUR" and (text := self._source_text(child, owner)):
                    self._line(draft, "Quelle zum Namen", f"Quelle zum Namen: {text}")

    @staticmethod
    def _split_name(node: Node) -> tuple[str, str, str]:
        """(Vornamen, Nachname, Zusatz). Text („Karl /Berger/“) und Teile (GIVN, SPFX + SURN)
        können sich widersprechen – es gewinnt, was mehr Wörter hat, bei Gleichstand die Teile."""
        match = re.match(r"^([^/]*)/([^/]*)/?(.*)$", node.value)
        if match:
            given, surname, suffix = (_clean(g) for g in match.groups())
        else:
            given, surname, suffix = _clean(node.value), "", ""
        givn = _clean(node.value_of("GIVN") or "")
        surn = _clean(node.value_of("SURN") or "")
        if surn:
            surn = _full_name(_clean(node.value_of("SPFX") or ""), surn)

        def pick(part: str, text: str) -> str:
            return part if part and len(part.split()) >= len(text.split()) else text

        return pick(givn, given), pick(surn, surname), suffix

    def _line(self, draft: _Draft, label: str, line: str) -> None:
        draft.lines.append(line)
        self.report.in_notes[label] += 1

    def _main_event(self, node: Node, draft: _Draft, label: str) -> tuple[FuzzyDate | None, str]:
        """Geburt/Tod ins Feld; Unlesbares und weitere Angaben in die Anmerkungen."""
        owner = self._owner(draft)
        parsed, date_text = self._date_text(node)
        extras = self._details(node, owner)
        if date_text and parsed is None:
            self.report.dates.append(f"{owner}: {label} „{date_text}“")
            extras.insert(0, date_text)
        if extras:
            self._line(draft, label, f"{label}: {', '.join(extras)}")
        return parsed, _clean(node.value_of("PLAC") or "")

    @staticmethod
    def _owner(draft: _Draft) -> str:
        p = draft.person
        return _full_name(p.given_names, p.surname) or "(ohne Namen)"

    def _reference(self, node: Node, draft: _Draft) -> None:
        """ALIA (dieselbe Person unter anderem Namen) und ASSO (Bezugsperson, z. B. Pate)."""
        if _is_pointer(node.value):
            record = self.file.by_xref.get(node.value)
            name_node = record.first("NAME") if record is not None else None
            name = _full_name(*self._split_name(name_node)[:2]) if name_node else node.value
        else:
            name = _clean(node.value)
        if not name:
            return
        if node.tag == "ALIA":
            self._line(draft, "Alias", f"Alias: {name}")
            return
        relation = _clean(node.value_of("RELA") or "")
        line = f"Bezugsperson: {name} ({relation})" if relation else f"Bezugsperson: {name}"
        self._line(draft, "Bezugsperson", line)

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
            if tag in LINK_NOTES:  # Verknüpfung selbst: _collect_families; hier nur Notizen
                for note in node.all("NOTE"):
                    if text := self._note_text(note, owner):
                        self._line(draft, LINK_NOTES[tag], f"{LINK_NOTES[tag]}: {text}")
            elif tag in ("ALIA", "ASSO"):
                self._reference(node, draft)
            elif tag == "SEX":
                value = node.value.strip().upper()
                if (node.value_of(SEX_TAG) or "").strip().upper() == "X":
                    value = "X"
                person.sex = SEX_VALUES.get(value, "U")
            elif tag == "BIRT" and not seen_birth:
                seen_birth = True
                person.birth_date, place = self._main_event(node, draft, "Geburt")
                person.birth_place = place or None
            elif tag == "DEAT" and not seen_death:
                seen_death = True
                person.deceased = True
                person.death_date, place = self._main_event(node, draft, "Tod")
                person.death_place = place or None
            elif tag == "OCCU" and _plain(node.value):
                occupations.append(_clean(node.value))
            elif tag == "NOTE":
                text = self._note_text(node, owner)
                if text:
                    draft.texts.append(text)
            elif tag == "SOUR":
                text = self._source_text(node, owner)
                if text:
                    self._line(draft, "Quelle", f"Quelle: {text}")
            elif tag == "OBJE":
                self._photo(node, owner)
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
                fam = by_xref.get(famc.value)
                if fam is None:
                    self._missing_family(indi.xref, famc.value)
                elif indi.xref not in fam.children:
                    fam.children.append(indi.xref)
                    fam.relations[indi.xref] = self._relation(indi.xref, fam, None)

    def _known_person(self, ref: str, family_xref: str) -> bool:
        if ref in self.drafts:
            return True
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

    def _family_lines(self, fam: _FamilyDraft, family: Family) -> None:
        """MARR/DIV in die Felder, alles andere als Zeilen an beide Partner."""
        record = fam.record
        lines: list[tuple[str, str]] = []
        seen_marr = seen_div = False
        for node in record.children:
            tag = node.tag
            if tag in ("HUSB", "WIFE", "CHIL", KIND_TAG) or tag in IGNORED:
                continue
            if tag == "MARR" and not seen_marr:
                seen_marr = True
                family.kind = "marriage"
                parsed, date_text = self._date_text(node)
                family.marriage_date = parsed
                family.marriage_place = _clean(node.value_of("PLAC") or "") or None
                extras = self._details(node, fam.xref)
                if date_text and parsed is None:
                    self.report.dates.append(f"{self._couple(fam)}: Hochzeit „{date_text}“")
                    extras.insert(0, date_text)
                if extras:
                    lines.append(("Hochzeit", ", ".join(extras)))
            elif tag == "DIV" and not seen_div:
                seen_div = True
                parsed, date_text = self._date_text(node)
                family.end_date = parsed
                place = _clean(node.value_of("PLAC") or "")
                extras = [f"in {place}"] if place else []
                extras += self._details(node, fam.xref)
                if parsed is None:
                    if date_text:
                        self.report.dates.append(f"{self._couple(fam)}: Scheidung „{date_text}“")
                    extras.insert(0, date_text or "Datum unbekannt")
                if extras:
                    lines.append(("Scheidung", ", ".join(extras)))
            elif tag == "EVEN" and (node.value_of(FIELD_TAG) or "").strip() in ("start", "end"):
                # Beginn/Ende einer Familie ohne Ehe aus dem eigenen Export
                parsed, date_text = self._date_text(node)
                place = _clean(node.value_of("PLAC") or "") or None
                if node.value_of(FIELD_TAG).strip() == "start":
                    family.marriage_date, family.marriage_place = parsed, place
                else:
                    family.end_date = parsed
                label = _clean(node.value_of("TYPE") or "") or LABELS["EVEN"]
                extras = self._details(node, fam.xref, skip_type=True)
                if date_text and parsed is None:
                    self.report.dates.append(f"{self._couple(fam)}: {label} „{date_text}“")
                    extras.insert(0, date_text)
                if extras:
                    lines.append((label, ", ".join(extras)))
            elif tag == "NOTE":
                text = self._note_text(node, fam.xref)
                if text:
                    lines.append(("Anmerkung", text))
            elif tag == "SOUR":
                text = self._source_text(node, fam.xref)
                if text:
                    lines.append(("Quelle", text))
            elif tag == "OBJE":
                self._photo(node, f"Familie {self._couple(fam)}")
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

    # --- Ablauf ------------------------------------------------------------------------------

    def run(self) -> ImportReport:
        head = next(iter(self.file.records_of("HEAD")), None)
        sour = head.first("SOUR") if head is not None else None
        if sour is not None:
            self.report.source = _clean(sour.value_of("NAME") or sour.value) or None

        for indi in self.file.records_of("INDI"):
            xref = indi.xref or f"(ohne Kennung, Zeile {indi.line})"
            if xref in self.drafts:
                self.report.problems.append(f"Person {xref} steht doppelt in der Datei.")
                continue
            self.drafts[xref] = self._person(indi)

        self._collect_families()
        self._cut_cycles()

        families: list[tuple[_FamilyDraft, Family]] = []
        for fam in self.families:
            if not any(fam.partners) and not fam.children:
                self.report.problems.append(f"Familie {fam.xref} ist leer – übersprungen.")
                continue
            family = Family(kind="unknown")
            self._family_lines(fam, family)
            families.append((fam, family))

        for draft in self.drafts.values():
            parts = ["\n".join(draft.texts), "\n".join(draft.lines)]
            draft.person.notes = "\n\n".join(part for part in parts if part) or None
            self.session.add(draft.person)
        self.session.flush()

        for fam, family in families:
            ids = [None if p is None else self.drafts[p].person.id for p in fam.partners]
            family.partner1_id, family.partner2_id = ids
            family.children = [
                FamilyChild(
                    child_id=self.drafts[child].person.id,
                    relation=fam.relations.get(child, "birth"),
                    position=index,
                )
                for index, child in enumerate(fam.children)
            ]
            self.session.add(family)
        self.session.flush()

        self.report.persons = len(self.drafts)
        self.report.families = len(families)
        return self.report


def import_gedcom(session: Session, file: GedcomFile) -> ImportReport:
    """Legt alle Personen und Familien der Datei in `session` an (flush, kein commit)."""
    return _Importer(session, file).run()

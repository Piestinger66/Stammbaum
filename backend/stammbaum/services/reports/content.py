"""Inhalt der Berichte als reine Datenobjekte (Plan 22).

Hier ist schon alles entschieden: anonymisiert, nummeriert, mit Fußnoten. pdf.py setzt nur noch,
was hier steht – Daten eines anonymisierten Lebenden erreichen den PDF-Satz gar nicht.

Personenblatt: ausführlich nur die Hauptperson (Lebensdaten, Foto, Anmerkungen, Belege) und die
Verbindungen ihrer Familien. Eltern, Geschwister, Partner und Kinder erscheinen mit einer kurzen
Lebenszeile ohne Belege – deren Einzelheiten gehören auf ihr eigenes Personenblatt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from stammbaum.services.reports import text

if TYPE_CHECKING:
    from stammbaum.services.reports.index import TreeIndex


@dataclass(frozen=True)
class Line:
    text: str  # fertig formuliert, z. B. "* 12. März 1890 in Novi Sad"
    refs: tuple[int, ...] = ()  # Fußnotennummern (1-basiert)


@dataclass
class Entry:
    person_id: int | None  # None: Platzhalter wie „Partner unbekannt“
    number: str  # "12", "1.2.1" oder "" (Personenblatt)
    name: str  # "Dr. Karl Berger (geb. Lindner)" bzw. "Lebende Person"
    lines: list[Line] = field(default_factory=list)
    photo: Path | None = None  # schon geprüft über photos.photo_file()
    see: str | None = None  # "siehe Nr. 12" bei Doppelten – dann keine lines/photo
    notes: str | None = None  # Anmerkungen im Volltext
    indent: int = 0  # Nachkommenliste: Generationstiefe; Personenblatt: Kinder unter Partner
    partners: list[Line] = field(default_factory=list)  # "⚭ 1912 in Wien mit …"
    name_refs: tuple[int, ...] = ()  # Belege zum Namen, „allgemein“ und zu fehlenden Angaben


@dataclass
class Section:
    heading: str  # "2. Generation – Eltern", "Eltern", "Partner und Kinder"
    entries: list[Entry]


@dataclass
class Report:
    title: str  # "Ahnenliste von Karl Berger"
    summary: str  # "5 Generationen, 23 Personen" (Personenblatt: "")
    tree_name: str
    sections: list[Section]
    footnotes: list[str]  # Index i → Fußnote i+1
    empty_hint: str | None = None  # "Keine Vorfahren eingetragen."
    filename: str = ""  # "Ahnenliste Karl Berger.pdf" (bereinigt)


@dataclass(frozen=True)
class ReportOptions:
    photos: bool = True
    sources: bool = True
    notes: bool = True
    anonymize_living: bool = False
    generations: int | None = None  # None = alle; sonst 1–99


def _short(index: TreeIndex, person_id: int, suffix: str | None = None) -> Entry:
    """Angehöriger im Personenblatt: Name und Lebenszeile, ohne Belege, Foto und Anmerkungen."""
    name = index.name(person_id)
    if suffix and not index.is_hidden(person_id):
        name += f" ({suffix})"
    return Entry(person_id, "", name, index.life_lines(person_id))


def _parents(index: TreeIndex, person_id: int) -> list[Entry]:
    entries: list[Entry] = []
    for family in index.parents_of(person_id):
        kind = text.PARENTS_OF_KIND.get(index.relation(family, person_id))
        for parent_id in index.partner_ids(family):
            entry = _short(index, parent_id)
            if kind:
                entry.lines.insert(0, Line(kind))
            entries.append(entry)
    return entries


def _siblings(index: TreeIndex, person_id: int) -> list[Entry]:
    """Voll- und Halbgeschwister je einmal, in der Reihenfolge der Elternfamilien."""
    seen = {person_id}
    entries: list[Entry] = []
    for family in index.parents_of(person_id):
        for link in family.children:
            if link.child_id not in seen:
                seen.add(link.child_id)
                entries.append(_short(index, link.child_id))
    return entries


def _families(index: TreeIndex, person_id: int) -> list[Entry]:
    entries: list[Entry] = []
    for family in index.families_of(person_id):
        partner_id = index.partner_of(family, person_id)
        if partner_id is None:
            entry = Entry(None, "", text.UNKNOWN_PARTNER)
        else:
            entry = _short(index, partner_id)
        entry.lines[:0] = index.union_lines(family)
        entries.append(entry)
        for link in family.children:
            child = _short(index, link.child_id, text.RELATION_SUFFIX.get(link.relation))
            child.indent = 1
            entries.append(child)
    return entries


def person_sheet(index: TreeIndex, person_id: int) -> Report:
    """Personenblatt; LookupError bei unbekannter Person."""
    index.require(person_id)
    name = index.name(person_id)
    main = Entry(
        person_id,
        "",
        name,
        name_refs=index.name_refs(person_id),
        lines=index.facts(person_id),
        photo=index.photo(person_id),
        notes=index.notes(person_id),
    )
    parts = [
        ("Lebensdaten", [main]),
        ("Eltern", _parents(index, person_id)),
        ("Geschwister", _siblings(index, person_id)),
        ("Partner und Kinder", _families(index, person_id)),
    ]
    title = f"Personenblatt: {name}"
    return Report(
        title=title,
        summary="",
        tree_name=index.tree_name,
        sections=[Section(heading, entries) for heading, entries in parts if entries],
        footnotes=index.footnotes,
        filename=text.safe_filename(f"Personenblatt {name}"),
    )

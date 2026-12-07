"""Inhalt der Berichte als reine Datenobjekte (Plan 22).

Hier ist schon alles entschieden: anonymisiert, nummeriert, mit Fußnoten. pdf.py setzt nur noch,
was hier steht – Daten eines anonymisierten Lebenden erreichen den PDF-Satz gar nicht.

Ahnenliste (Kekule, Breitensuche) und Nachkommenliste (d'Aboville, Tiefensuche mit eigenem Stapel –
keine Rekursion): Wer schon vorkam, erscheint nur noch als „siehe Nr. …“, ohne seine Vorfahren
bzw. Nachkommen erneut aufzuführen. Das fängt Ahnenschwund ab und lässt auch Kreise aus
fehlerhaften Importen enden.

Personenblatt: ausführlich nur die Hauptperson (Lebensdaten, Foto, Anmerkungen, Belege) und die
Verbindungen ihrer Familien. Eltern, Geschwister, Partner und Kinder erscheinen mit einer kurzen
Lebenszeile ohne Belege – deren Einzelheiten gehören auf ihr eigenes Personenblatt.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from stammbaum.services.photos import Crop
from stammbaum.services.reports import text

if TYPE_CHECKING:
    from stammbaum.db.models import Family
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
    crop: Crop | None = None  # gewählter Bildausschnitt des Fotos (sonst Standardausschnitt)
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


# Höchstens so viele Generationen – auch bei „alle“. Mehr kommt in echten Stammbäumen nicht vor;
# eine fehlerhafte oder böswillige Importkette ließe sonst Kekule-Zahlen über Pythons Grenze für
# Zahl→Text wachsen (Absturz) und d'Aboville-Nummern quadratisch (Speicher, Rechenzeit).
MAX_GENERATIONS = 99


@dataclass(frozen=True)
class ReportOptions:
    photos: bool = True
    sources: bool = True
    notes: bool = True
    anonymize_living: bool = False
    generations: int | None = None  # None = alle (höchstens MAX_GENERATIONS); sonst 1–99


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
        crop=index.crop(person_id),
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


# --- Listen ----------------------------------------------------------------------------------


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _summary(generations: int, persons: int) -> str:
    return (
        f"{_count(generations, 'Generation', 'Generationen')}, "
        f"{_count(persons, 'Person', 'Personen')}"
    )


def _name(index: TreeIndex, person_id: int, suffix: str | None) -> str:
    name = index.name(person_id)
    return f"{name} ({suffix})" if suffix and not index.is_hidden(person_id) else name


def _full(
    index: TreeIndex, person_id: int, number: str, indent: int = 0, suffix: str | None = None
) -> Entry:
    """Ausführlicher Eintrag; Reihenfolge der Aufrufe = Reihenfolge der Fußnoten."""
    name_refs = index.name_refs(person_id)
    return Entry(
        person_id,
        number,
        _name(index, person_id, suffix),
        lines=index.facts(person_id),
        photo=index.photo(person_id),
        crop=index.crop(person_id),
        notes=index.notes(person_id),
        indent=indent,
        name_refs=name_refs,
    )


def _within(limit: int | None, generation: int) -> bool:
    """Darf hinter dieser Generation noch eine kommen? „Alle“ endet bei MAX_GENERATIONS."""
    return generation < min(limit or MAX_GENERATIONS, MAX_GENERATIONS)


def ancestors(index: TreeIndex, person_id: int) -> Report:
    """Ahnenliste nach Kekule: 1 Proband, Vater 2n, Mutter 2n+1. LookupError bei unbekannter
    Person. Die Ehe der Eltern steht beim Vater (ohne Vater bei der Mutter)."""
    index.require(person_id)
    limit = index.options.generations
    seen: dict[int, int] = {}
    generations: dict[int, list[Entry]] = {}
    # (Person, Kekule-Nummer, Generation, Elternfamilie, deren Ehe beim Eintrag steht)
    queue: deque[tuple[int, int, int, Family | None]] = deque([(person_id, 1, 1, None)])
    while queue:
        pid, number, generation, union = queue.popleft()
        entries = generations.setdefault(generation, [])
        if pid in seen:
            entries.append(Entry(pid, str(number), index.name(pid), see=f"siehe Nr. {seen[pid]}"))
            continue
        seen[pid] = number
        entry = _full(index, pid, str(number))
        if union is not None:
            entry.partners = index.union_lines(union, bare=False)
        entries.append(entry)
        family = index.birth_family(pid) if _within(limit, generation) else None
        if family is None:
            continue
        father, mother = index.father_mother(family)
        if father is not None:
            queue.append((father, 2 * number, generation + 1, family))
        if mother is not None:
            queue.append((mother, 2 * number + 1, generation + 1, None if father else family))
    name = index.name(person_id)
    return Report(
        title=f"Ahnenliste von {name}",
        summary=_summary(len(generations), len(seen)),
        tree_name=index.tree_name,
        sections=[Section(text.ancestor_generation(g), e) for g, e in generations.items()],
        footnotes=index.footnotes,
        empty_hint="Keine Vorfahren eingetragen." if len(generations) == 1 else None,
        filename=text.safe_filename(f"Ahnenliste {name}"),
    )


def _children(index: TreeIndex, person_id: int) -> list[tuple[int, str]]:
    """Kinder über alle Familien der Person fortlaufend, jedes einmal (Kind, Beziehung)."""
    counted: set[int] = set()
    children: list[tuple[int, str]] = []
    for family in index.families_of(person_id):
        for link in family.children:
            if link.child_id not in counted:
                counted.add(link.child_id)
                children.append((link.child_id, link.relation))
    return children


def descendants(index: TreeIndex, person_id: int) -> Report:
    """Nachkommenliste nach d'Aboville (1, 1.1, 1.1.1 …) in Tiefenreihenfolge; Partner je
    Familie beim Eintrag. LookupError bei unbekannter Person."""
    index.require(person_id)
    limit = index.options.generations
    seen: dict[int, str] = {}
    entries: list[Entry] = []
    depth_reached = 0
    # (Person, Nummer, Generation, Beziehung zu den Eltern)
    stack: list[tuple[int, str, int, str]] = [(person_id, "1", 1, "birth")]
    while stack:
        pid, number, generation, relation = stack.pop()
        suffix = text.RELATION_SUFFIX.get(relation)
        if pid in seen:
            name = _name(index, pid, suffix)
            see = f"siehe Nr. {seen[pid]}"
            entries.append(Entry(pid, number, name, see=see, indent=generation - 1))
            continue
        seen[pid] = number
        depth_reached = max(depth_reached, generation)
        entry = _full(index, pid, number, generation - 1, suffix)
        lines = (index.partner_line(f, pid) for f in index.families_of(pid))
        entry.partners = [line for line in lines if line is not None]
        entries.append(entry)
        if _within(limit, generation):
            children = _children(index, pid)
            for position in range(len(children), 0, -1):  # rückwärts: 1.1 kommt zuerst dran
                child, child_relation = children[position - 1]
                stack.append((child, f"{number}.{position}", generation + 1, child_relation))
    name = index.name(person_id)
    has_children = bool(_children(index, person_id))
    return Report(
        title=f"Nachkommenliste von {name}",
        summary=_summary(depth_reached, len(seen)),
        tree_name=index.tree_name,
        # Ein Abschnitt ohne Überschrift: Tiefenreihenfolge mit Einrückung statt Generationsblöcken
        sections=[Section("", entries)],
        footnotes=index.footnotes,
        empty_hint=None if has_children else "Keine Nachkommen eingetragen.",
        filename=text.safe_filename(f"Nachkommenliste {name}"),
    )

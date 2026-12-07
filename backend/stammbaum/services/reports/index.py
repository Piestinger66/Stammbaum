"""TreeIndex: der ganze Baum einmal geladen und nachschlagbar gemacht (Plan 22).

Kennt die Berichtsoptionen und wendet sie an: Wer als lebend anonymisiert wird, liefert hier nur
noch „Lebende Person“ – keine Zeilen, kein Foto, keine Anmerkungen, keine Belege. Familien mit
einem solchen Partner behalten die Art der Verbindung, verlieren aber Datum, Ort und Belege.

Fußnoten: `cite()` vergibt Nummern in der Reihenfolge der Aufrufe (= Reihenfolge im Bericht);
gleiche Quelle mit gleicher Fundstelle bekommt dieselbe Nummer. Deshalb gehört zu jedem Bericht
ein eigener TreeIndex.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from stammbaum.db.models import Citation, Family, Person, Place, Source
from stammbaum.domain.living import is_living
from stammbaum.services.families import list_families
from stammbaum.services.persons import list_persons
from stammbaum.services.photos import Crop, crop_of, photo_file
from stammbaum.services.reports import text
from stammbaum.services.reports.content import Line, ReportOptions
from stammbaum.services.sources import all_citations

# Angaben einer Person mit eigener Zeile; Belege zu anderen Angaben stehen am Namen.
PERSON_FACTS = ("birth", "death", "occupation")
CiteKey = tuple[str, int, str]  # ("person"|"family", id, Angabe)


def _place(place: Place | None) -> str | None:
    return text.place_text(place.name, place.parish) if place is not None else None


def source_text(source: Source, page: str | None) -> str:
    """Fußnote: „Titel, Autor, Archiv, Signatur, Fundstelle“ – leere Teile entfallen."""
    parts = (source.title, source.author, source.repository, source.call_number, page)
    return ", ".join(p.strip() for p in parts if p and p.strip())


@dataclass
class TreeIndex:
    options: ReportOptions
    photo_dir: Path
    tree_name: str = ""
    persons: dict[int, Person] = field(default_factory=dict)
    parents: dict[int, list[Family]] = field(default_factory=dict)  # Kind → Elternfamilien
    unions: dict[int, list[Family]] = field(default_factory=dict)  # Partner → eigene Familien
    citations: dict[CiteKey, list[Citation]] = field(default_factory=dict)
    living: set[int] = field(default_factory=set)  # nur bei anonymize_living gefüllt
    footnotes: list[str] = field(default_factory=list)
    _numbers: dict[tuple[int, str], int] = field(default_factory=dict)

    @classmethod
    def load(
        cls,
        session: Session,
        photo_dir: Path,
        options: ReportOptions,
        today: date | None = None,
        tree_name: str = "",
    ) -> TreeIndex:
        persons = list_persons(session)
        families = list_families(session)
        index = cls(options=options, photo_dir=photo_dir, tree_name=tree_name)
        index.persons = {p.id: p for p in persons}
        parents: dict[int, list[Family]] = defaultdict(list)
        unions: dict[int, list[Family]] = defaultdict(list)
        for family in families:
            for partner_id in index.partner_ids(family):
                unions[partner_id].append(family)
            for link in family.children:
                parents[link.child_id].append(family)
        index.parents, index.unions = dict(parents), dict(unions)
        if options.anonymize_living:
            reference = today or date.today()
            index.living = {p.id for p in persons if is_living(p, reference)}
        if options.sources:
            index.citations = index._group(all_citations(session), families)
        return index

    def _group(self, citations: Iterable[Citation], families: list[Family]) -> dict:
        """Belege nach Besitzer und Angabe; die von Anonymisierten bleiben ganz draußen."""
        hidden = {f.id for f in families if self.family_hidden(f)}
        grouped: dict[CiteKey, list[Citation]] = defaultdict(list)
        for citation in citations:  # schon nach Position sortiert
            if citation.person_id is not None:
                if citation.person_id not in self.living:
                    grouped[("person", citation.person_id, citation.fact)].append(citation)
            elif citation.family_id is not None and citation.family_id not in hidden:
                grouped[("family", citation.family_id, citation.fact)].append(citation)
        return dict(grouped)

    # --- Nachschlagen ------------------------------------------------------------------------

    def require(self, person_id: int) -> Person:
        person = self.persons.get(person_id)
        if person is None:
            raise LookupError(f"Person {person_id} nicht gefunden")
        return person

    def is_hidden(self, person_id: int) -> bool:
        return person_id in self.living

    def family_hidden(self, family: Family) -> bool:
        return any(pid in self.living for pid in self.partner_ids(family))

    @staticmethod
    def partner_ids(family: Family) -> list[int]:
        return [pid for pid in (family.partner1_id, family.partner2_id) if pid is not None]

    @staticmethod
    def partner_of(family: Family, person_id: int) -> int | None:
        if family.partner1_id == person_id:
            return family.partner2_id
        return family.partner1_id

    @staticmethod
    def relation(family: Family, child_id: int) -> str:
        return next((c.relation for c in family.children if c.child_id == child_id), "birth")

    def parents_of(self, person_id: int) -> list[Family]:
        return self.parents.get(person_id, [])

    def families_of(self, person_id: int) -> list[Family]:
        return self.unions.get(person_id, [])

    # --- Texte -------------------------------------------------------------------------------

    def name(self, person_id: int) -> str:
        if person_id in self.living:
            return text.LIVING
        p = self.persons[person_id]
        return text.display_name(p.title, p.given_names or "", p.surname or "", p.birth_name)

    def _fact_lines(self, person: Person) -> dict[str, str]:
        lines: dict[str, str] = {}
        birth = text.event("*", person.birth_date, _place(person.birth_place_ref))
        if birth:
            lines["birth"] = birth
        death = text.event("†", person.death_date, _place(person.death_place_ref))
        if death is None and person.deceased:
            death = "† verstorben"
        if death:
            lines["death"] = death
        if person.occupation and person.occupation.strip():
            lines["occupation"] = f"Beruf: {person.occupation.strip()}"
        return lines

    def facts(self, person_id: int) -> list[Line]:
        """Geburt, Tod, Beruf – je eine Zeile mit ihren Belegen; leere Angaben entfallen."""
        if person_id in self.living:
            return []
        lines = self._fact_lines(self.persons[person_id])
        return [
            Line(value, self.cite(self.citations_for("person", person_id, fact)))
            for fact, value in lines.items()
        ]

    def name_refs(self, person_id: int) -> tuple[int, ...]:
        """Belege „allgemein“, zum Namen und zu Angaben ohne eigene Zeile."""
        if person_id in self.living:
            return ()
        present = self._fact_lines(self.persons[person_id])
        facts = ["general", "name"] + [f for f in PERSON_FACTS if f not in present]
        found = [c for f in facts for c in self.citations_for("person", person_id, f)]
        return self.cite(found)

    def life_lines(self, person_id: int) -> list[Line]:
        """Kurze Lebenszeile „* … , † …“ ohne Belege (Angehörige im Personenblatt)."""
        if person_id in self.living:
            return []
        p = self.persons[person_id]
        line = text.life_line(
            p.birth_date, _place(p.birth_place_ref), p.death_date, _place(p.death_place_ref)
        )
        return [Line(line)] if line else []

    def union_lines(self, family: Family, bare: bool = True) -> list[Line]:
        """Beginn („⚭ 1912 in Graz“) und Ende („geschieden 1930“) einer Verbindung.

        bare=False: ohne Datum und Ort kein bloßes Wort „verheiratet“ (Ahnenliste)."""
        kind = family.kind if family.kind in text.UNION_SYMBOL else "unknown"
        if self.family_hidden(family):
            word = text.UNION_WORD[kind] if bare else None
            return [Line(word)] if word else []
        place = _place(family.marriage_place_ref)
        start = text.event(text.UNION_SYMBOL[kind], family.marriage_date, place)
        end = text.event(text.UNION_END[kind], family.end_date, None)
        found = self.citations_for("family", family.id, "general") + self.citations_for(
            "family", family.id, "marriage"
        )
        end_found = self.citations_for("family", family.id, "end")
        if end is None:  # Belege zum Ende ohne Endzeile stehen an der Beginnzeile
            found, end_found = found + end_found, []
        # Ohne Datum/Ort: Wort („verheiratet“); bei unbekannter Art nur, wenn Belege dranhängen
        word = start or text.UNION_WORD[kind] or (text.UNION_SYMBOL[kind] if found else None)
        if not bare and start is None:
            word = None
            end_found = found + end_found  # Belege dann an der Endzeile (falls es eine gibt)
        lines: list[Line] = []
        if word:
            lines.append(Line(word, self.cite(found)))
        if end:
            lines.append(Line(end, self.cite(end_found)))
        return lines

    def partner_line(self, family: Family, person_id: int) -> Line | None:
        """Nachkommenliste: „⚭ 1912 in Wien mit Hans Lindner (* 1890, † 1960), geschieden 1930“.

        Ohne Datum/Ort „⚭ mit …“; mit lebendem Partner (anonymisiert) nur Art und Name. Ohne
        Partner und ohne Angaben keine Zeile."""
        kind = family.kind if family.kind in text.UNION_SYMBOL else "unknown"
        symbol = text.UNION_SYMBOL[kind]
        hidden = self.family_hidden(family)
        start = None
        if not hidden:
            start = text.event(symbol, family.marriage_date, _place(family.marriage_place_ref))
        words = [start or symbol]
        partner_id = self.partner_of(family, person_id)
        if partner_id is not None:
            partner = self.name(partner_id)
            life = self.life_lines(partner_id)
            words.append(f"mit {partner} ({life[0].text})" if life else f"mit {partner}")
        line = " ".join(words)
        if hidden:  # nur Art und Name – ohne bekannten Partner bliebe ein einzelnes Wort
            return Line(line) if partner_id is not None else None
        end = text.event(text.UNION_END[kind], family.end_date, None)
        if end:
            line += f", {end}"
        if partner_id is None and start is None and end is None:
            return None
        found = [
            c
            for fact in ("general", "marriage", "end")
            for c in self.citations_for("family", family.id, fact)
        ]
        return Line(line, self.cite(found))

    def birth_family(self, person_id: int) -> Family | None:
        """Elternfamilie für die Ahnenliste: die leibliche, sonst die erste eingetragene."""
        families = self.parents_of(person_id)
        for family in families:
            if self.relation(family, person_id) == "birth":
                return family
        return families[0] if families else None

    def father_mother(self, family: Family) -> tuple[int | None, int | None]:
        """Vater und Mutter (Kekule 2n/2n+1) über das Geschlecht, sonst Partner 1/2."""
        first, second = family.partner1_id, family.partner2_id
        sex = {pid: self.persons[pid].sex for pid in self.partner_ids(family)}
        if second is None and sex.get(first) == "F":
            return None, first
        if sex.get(first) == "F" or sex.get(second) == "M":
            first, second = second, first
        return first, second

    def photo(self, person_id: int) -> Path | None:
        if not self.options.photos or person_id in self.living:
            return None
        path = photo_file(self.persons[person_id], self.photo_dir, "full")
        return path if path is not None and path.is_file() else None

    def crop(self, person_id: int) -> Crop | None:
        return None if self.photo(person_id) is None else crop_of(self.persons[person_id])

    def notes(self, person_id: int) -> str | None:
        if not self.options.notes or person_id in self.living:
            return None
        value = (self.persons[person_id].notes or "").strip()
        return value or None

    # --- Belege ------------------------------------------------------------------------------

    def citations_for(self, owner: str, owner_id: int, fact: str) -> list[Citation]:
        return self.citations.get((owner, owner_id, fact), [])

    def cite(self, citations: Iterable[Citation]) -> tuple[int, ...]:
        """Fußnotennummern der Belege (neue werden angehängt), ohne Doppelte, aufsteigend."""
        numbers: set[int] = set()
        for citation in citations:
            key = (citation.source_id, (citation.page or "").strip())
            number = self._numbers.get(key)
            if number is None:
                self.footnotes.append(source_text(citation.source, citation.page))
                number = self._numbers[key] = len(self.footnotes)
            numbers.add(number)
        return tuple(sorted(numbers))

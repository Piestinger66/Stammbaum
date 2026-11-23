"""Datenbankmodell – orientiert sich an GEDCOM (Person + Familie)."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKey, String, Text, false
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from stammbaum.db.types import FuzzyDateType
from stammbaum.domain.fuzzy_date import FuzzyDate


class Base(DeclarativeBase):
    pass


def place_key(name: str) -> str:
    """Vergleichsschlüssel eines Ortsnamens: Leerraum vereinheitlicht, ohne Groß-/Kleinschreibung.

    „ münchen “ und „München“ sind derselbe Ort. Gleiche Regel in der Migration …_places.py.
    """
    return " ".join(name.split()).casefold()


class Place(Base):
    """Ort (Plan 19): einmal angelegt, an Geburt, Tod und Heirat verwendet."""

    __tablename__ = "place"
    __table_args__ = (
        CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="place_coordinates"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    # place_key(name) – eindeutig; SQLite kann casefold nicht selbst (services/places.py pflegt ihn)
    name_key: Mapped[str] = mapped_column(String(200), unique=True)
    parish: Mapped[str | None] = mapped_column(String(200))  # Kirchengemeinde
    latitude: Mapped[float | None] = mapped_column()  # −90 … 90
    longitude: Mapped[float | None] = mapped_column()  # −180 … 180
    note: Mapped[str | None] = mapped_column(Text)


# Ein verwendeter Ort lässt sich nicht löschen (RESTRICT) – services/places.py meldet das vorher.
def _place_fk() -> Mapped[int | None]:
    return mapped_column(ForeignKey("place.id", ondelete="RESTRICT"), index=True)


def _place_ref(column: str) -> Mapped["Place | None"]:
    # selectin: der ganze Baum lädt die Orte mit einer Abfrage statt einer je Person
    return relationship(foreign_keys=column, lazy="selectin")


class Person(Base):
    __tablename__ = "person"

    id: Mapped[int] = mapped_column(primary_key=True)
    given_names: Mapped[str] = mapped_column(String(200), default="")
    surname: Mapped[str] = mapped_column(String(200), default="")
    birth_name: Mapped[str | None] = mapped_column(String(200))
    title: Mapped[str | None] = mapped_column(String(100))
    # M = männlich, F = weiblich, X = divers, U = unbekannt (wie GEDCOM)
    sex: Mapped[str] = mapped_column(String(1), default="U")
    birth_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())
    birth_place_id: Mapped[int | None] = _place_fk()
    death_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())
    death_place_id: Mapped[int | None] = _place_fk()
    # "verstorben", auch ohne bekanntes Sterbedatum – für den Datenschutz-Filter (Plan 9).
    deceased: Mapped[bool] = mapped_column(default=False, server_default=false())
    occupation: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    photo_path: Mapped[str | None] = mapped_column(String(500))  # Dateiname in data/photos
    # Quadratischer Ausschnitt fürs Vorschaubild, in Pixeln des gespeicherten Originals.
    photo_crop_left: Mapped[int | None] = mapped_column()
    photo_crop_top: Mapped[int | None] = mapped_column()
    photo_crop_size: Mapped[int | None] = mapped_column()

    birth_place_ref: Mapped[Place | None] = _place_ref("Person.birth_place_id")
    death_place_ref: Mapped[Place | None] = _place_ref("Person.death_place_id")

    # Ortsname als Text – so lesen API, Karte und GEDCOM-Export weiter wie vor Plan 19.
    @property
    def birth_place(self) -> str | None:
        return self.birth_place_ref.name if self.birth_place_ref else None

    @property
    def death_place(self) -> str | None:
        return self.death_place_ref.name if self.death_place_ref else None


class Family(Base):
    """Verbindung zweier Partner (beide optional) mit ihren Kindern – wie GEDCOM FAM."""

    __tablename__ = "family"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Wird ein Partner gelöscht, bleibt die Familie bestehen (Partner dann "unbekannt").
    partner1_id: Mapped[int | None] = mapped_column(ForeignKey("person.id", ondelete="SET NULL"))
    partner2_id: Mapped[int | None] = mapped_column(ForeignKey("person.id", ondelete="SET NULL"))
    # marriage | partnership | unknown
    kind: Mapped[str] = mapped_column(String(20), default="unknown")
    marriage_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())
    marriage_place_id: Mapped[int | None] = _place_fk()
    end_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())

    marriage_place_ref: Mapped[Place | None] = _place_ref("Family.marriage_place_id")

    @property
    def marriage_place(self) -> str | None:
        return self.marriage_place_ref.name if self.marriage_place_ref else None

    children: Mapped[list["FamilyChild"]] = relationship(
        back_populates="family",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="FamilyChild.position",
    )


class FamilyChild(Base):
    """Kind einer Familie. Der Primärschlüssel verhindert doppelte Einträge."""

    __tablename__ = "family_child"

    family_id: Mapped[int] = mapped_column(
        ForeignKey("family.id", ondelete="CASCADE"), primary_key=True
    )
    child_id: Mapped[int] = mapped_column(
        ForeignKey("person.id", ondelete="CASCADE"), primary_key=True
    )
    relation: Mapped[str] = mapped_column(String(10), default="birth")  # birth|adopted|foster
    position: Mapped[int] = mapped_column(default=0)  # Reihenfolge innerhalb der Familie

    family: Mapped[Family] = relationship(back_populates="children")


class Setting(Base):
    """Einstellungen der App als Schlüssel → JSON (z. B. "appearance").

    Bewusst allgemein gehalten: neue Einstellungen brauchen keine eigene Migration.
    """

    __tablename__ = "setting"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)


class View(Base):
    """Gespeicherte Ansicht: eigene Darstellung, Klapp-Zustand und Kartenpositionen (Plan 5)."""

    __tablename__ = "view"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    style: Mapped[str] = mapped_column(String(20), default="classic")  # wie schemas.StyleId
    # Eingeklappte Zweige: {"up": [ids], "down": [ids], "order": [keys]} (frontend collapse.ts)
    collapse: Mapped[Any] = mapped_column(JSON)
    sort: Mapped[int] = mapped_column(default=0)  # Reihenfolge in der Auswahlliste
    # Hintergrundbild (Plan 6, Schritt 5): Dateiname im Fotoordner, siehe services/backgrounds.py
    background_path: Mapped[str | None] = mapped_column(String(40), default=None)
    background_opacity: Mapped[float] = mapped_column(default=0.4, server_default="0.4")

    @property
    def background_url(self) -> str | None:
        """Adresse mit Versionsparameter – ein neues Bild hat eine neue Adresse (Cache)."""
        if not self.background_path:
            return None
        version = self.background_path.split("-", 1)[1].split(".", 1)[0]
        return f"/api/views/{self.id}/background?v={version}"


class ViewPosition(Base):
    """Position einer Personenkarte in einer Ansicht (linke obere Ecke).

    Familien-Knotenpunkte werden nicht gespeichert, sondern im Frontend aus den Partnern
    berechnet. `generation` steuert die Astbreite und lässt sich nach freiem Verschieben
    nicht mehr aus der Zeile ablesen.
    """

    __tablename__ = "view_position"

    view_id: Mapped[int] = mapped_column(
        ForeignKey("view.id", ondelete="CASCADE"), primary_key=True
    )
    person_id: Mapped[int] = mapped_column(
        ForeignKey("person.id", ondelete="CASCADE"), primary_key=True
    )
    x: Mapped[float] = mapped_column()
    y: Mapped[float] = mapped_column()
    generation: Mapped[int] = mapped_column(default=0)
    # Kartenfarbe in dieser Ansicht (Plan 6, Schritt 3b), z. B. "#aa3300"; None = keine.
    color: Mapped[str | None] = mapped_column(String(7), default=None)


class ViewText(Base):
    """Freier Text auf der Zeichenfläche einer Ansicht (Plan 6, Schritt 3)."""

    __tablename__ = "view_text"

    id: Mapped[int] = mapped_column(primary_key=True)
    view_id: Mapped[int] = mapped_column(ForeignKey("view.id", ondelete="CASCADE"), index=True)
    x: Mapped[float] = mapped_column()  # linke obere Ecke
    y: Mapped[float] = mapped_column()
    text: Mapped[str] = mapped_column(Text)
    size: Mapped[str] = mapped_column(String(10), default="medium")  # small | medium | large
    bold: Mapped[bool] = mapped_column(default=False)
    italic: Mapped[bool] = mapped_column(default=False)
    color: Mapped[str | None] = mapped_column(String(7))  # None = Schriftfarbe der Darstellung
    framed: Mapped[bool] = mapped_column(default=False)  # Rahmen mit Hintergrund
    # left | center | right; server_default, damit bestehende Zeilen beim Upgrade einen Wert haben
    align: Mapped[str] = mapped_column(String(10), default="left", server_default="left")


class Source(Base):
    """Quelle (Plan 18): einmal angelegt, an vielen Angaben verwendet – wie GEDCOM SOUR."""

    __tablename__ = "source"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    author: Mapped[str | None] = mapped_column(String(300))
    repository: Mapped[str | None] = mapped_column(String(300))  # Archiv
    call_number: Mapped[str | None] = mapped_column(String(300))  # Signatur
    url: Mapped[str | None] = mapped_column(String(2000))  # nur http/https (schemas.py)
    note: Mapped[str | None] = mapped_column(Text)


class Citation(Base):
    """Beleg: eine Quelle mit Fundstelle belegt eine Angabe einer Person oder Familie."""

    __tablename__ = "citation"
    __table_args__ = (
        CheckConstraint("(person_id IS NULL) <> (family_id IS NULL)", name="citation_one_owner"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Eine verwendete Quelle lässt sich nicht löschen (services/sources.py meldet das vorher).
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id", ondelete="RESTRICT"), index=True)
    person_id: Mapped[int | None] = mapped_column(
        ForeignKey("person.id", ondelete="CASCADE"), index=True
    )
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("family.id", ondelete="CASCADE"), index=True
    )
    # Person: general|name|birth|death|occupation · Familie: general|marriage|end
    fact: Mapped[str] = mapped_column(String(20))
    page: Mapped[str | None] = mapped_column(String(300))  # Fundstelle
    note: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(default=0)

    source: Mapped[Source] = relationship()
    images: Mapped[list["CitationImage"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="CitationImage.position"
    )


class CitationImage(Base):
    """Scan zu einem Beleg (Tranche B: Upload). Dateiname nach festem Muster."""

    __tablename__ = "citation_image"

    id: Mapped[int] = mapped_column(primary_key=True)
    citation_id: Mapped[int] = mapped_column(
        ForeignKey("citation.id", ondelete="CASCADE"), index=True
    )
    file: Mapped[str] = mapped_column(String(100))
    position: Mapped[int] = mapped_column(default=0)


class ResearchTask(Base):
    """Rechercheaufgabe (Plan 20): was noch herauszufinden ist – an einer Person oder allgemein."""

    __tablename__ = "research_task"
    __table_args__ = (
        CheckConstraint("priority IN ('high', 'normal', 'low')", name="research_task_priority"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL = allgemeine Aufgabe (ganzer Stammbaum); Person gelöscht → ihre Aufgaben mit
    person_id: Mapped[int | None] = mapped_column(
        ForeignKey("person.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(300))
    done: Mapped[bool] = mapped_column(default=False, server_default=false())
    done_at: Mapped[date | None] = mapped_column(Date)  # setzt das Programm beim Abhaken
    location: Mapped[str | None] = mapped_column(String(300))  # „wo suchen“
    priority: Mapped[str] = mapped_column(String(10), default="normal", server_default="normal")
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime)

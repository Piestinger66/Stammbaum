"""Ein- und Ausgabemodelle der API (Pydantic). Werden auch von services/ und seed.py genutzt."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from stammbaum.domain.fuzzy_date import FuzzyDate

Sex = Literal["M", "F", "X", "U"]
FamilyKind = Literal["marriage", "partnership", "unknown"]
ChildRelation = Literal["birth", "adopted", "foster"]


def _place_text(value: object) -> object:
    """Ortsname: Leerraum vereinheitlicht, leer → kein Ort (Plan 19)."""
    if isinstance(value, str):
        return " ".join(value.split()) or None
    return value


# Name eines Orts im Personen-/Familienformular; das Backend findet den Ort oder legt ihn an.
PlaceText = Annotated[
    Annotated[str, StringConstraints(max_length=200)] | None, BeforeValidator(_place_text)
]


class WarningOut(BaseModel):
    code: str
    message: str


class PersonIn(BaseModel):
    given_names: str = ""
    surname: str = ""
    birth_name: str | None = None
    title: str | None = None
    sex: Sex = "U"
    birth_date: FuzzyDate | None = None
    birth_place: PlaceText = None
    death_date: FuzzyDate | None = None
    death_place: PlaceText = None
    deceased: bool = False
    occupation: str | None = None
    notes: str | None = None


class PhotoCrop(BaseModel):
    """Quadratischer Ausschnitt fürs Vorschaubild, in Pixeln des Originals."""

    left: int = Field(ge=0)
    top: int = Field(ge=0)
    size: int = Field(ge=1)


class PersonOut(PersonIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    birth_place_id: int | None = None
    death_place_id: int | None = None
    warnings: list[WarningOut] = []
    # Berechnet (api/persons.py); bewusst nicht in PersonIn → normales Speichern lässt das Foto
    # unangetastet. Upload/Löschen laufen über /api/persons/{id}/photo.
    photo_url: str | None = None
    photo_crop: PhotoCrop | None = None
    # Anzahl Belege je Angabe (Plan 18), z. B. {"birth": 2}
    citation_counts: dict[str, int] = {}
    # Anzahl offener Rechercheaufgaben (Plan 20) – für das Kartenzeichen
    open_tasks: int = 0


class ChildLink(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    child_id: int
    relation: ChildRelation = "birth"


class FamilyIn(BaseModel):
    partner1_id: int | None = None
    partner2_id: int | None = None
    kind: FamilyKind = "unknown"
    marriage_date: FuzzyDate | None = None
    marriage_place: PlaceText = None
    end_date: FuzzyDate | None = None
    children: list[ChildLink] = []

    @model_validator(mode="after")
    def _check_members(self) -> "FamilyIn":
        if self.partner1_id is not None and self.partner1_id == self.partner2_id:
            raise ValueError("Partner 1 und Partner 2 müssen verschiedene Personen sein.")
        child_ids = [link.child_id for link in self.children]
        if len(child_ids) != len(set(child_ids)):
            raise ValueError("Ein Kind ist mehrfach in derselben Familie eingetragen.")
        return self


class FamilyOut(FamilyIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    marriage_place_id: int | None = None
    warnings: list[WarningOut] = []
    citation_counts: dict[str, int] = {}


class TreeOut(BaseModel):
    persons: list[PersonOut]
    families: list[FamilyOut]


# --- Darstellung ----------------------------------------------------------------------
# Muss mit frontend/src/lib/theme/styles.ts übereinstimmen (dort per Test abgesichert).
StyleId = Literal["classic", "branches"]
ColorSlot = Literal[
    "background", "card", "cardMale", "cardFemale", "cardStroke", "edge", "selected", "text"
]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$", to_lower=True)]


class Appearance(BaseModel):
    """Je Darstellung nur die vom Standard abweichenden Farben.

    Welche Darstellung zu sehen ist, legt seit Plan 5 die Ansicht fest (View.style). Ein altes
    Feld "style" in gespeicherten Werten oder Anfragen wird ignoriert.
    """

    colors: dict[StyleId, dict[ColorSlot, HexColor]] = {}
    # Kartenzeichen „🔍 n“ für offene Rechercheaufgaben (Plan 20); fehlt bei älteren Werten → an
    show_research: StrictBool = True

    @model_validator(mode="after")
    def _drop_empty(self) -> "Appearance":
        self.colors = {style: slots for style, slots in self.colors.items() if slots}
        return self


# --- Ansichten (Plan 5) -----------------------------------------------------------------
ViewName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Coordinate = Annotated[float, Field(allow_inf_nan=False)]


class Collapse(BaseModel):
    """Eingeklappte Zweige – Aufbau wie CollapseState in frontend/src/lib/tree/collapse.ts."""

    up: list[int] = []
    down: list[int] = []
    order: list[str] = []


class Position(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    person_id: int
    x: Coordinate
    y: Coordinate
    generation: int


class PersonsDelete(BaseModel):
    """Mehrere Personen auf einmal löschen (Plan 6, Schritt 3c)."""

    model_config = ConfigDict(extra="forbid")
    person_ids: Annotated[list[int], Field(min_length=1, max_length=10_000)]


class BackupOut(BaseModel):
    """Eine Sicherung in data/backups (Plan 8)."""

    name: str
    created: datetime
    reason: str | None  # None = von Hand erstellt, sonst z. B. „vor-loeschen“
    size: int  # Bytes
    persons: int | None  # None = Sicherung unlesbar/beschädigt


class RestoreResult(BaseModel):
    safety_backup: str  # Dateiname der vorher angelegten Sicherheitskopie


class PersonsDeleted(BaseModel):
    deleted: int
    backup: str  # Dateiname der vorher angelegten Sicherung in data/backups


class PositionOut(Position):
    """Gespeicherte Position mit Kartenfarbe (die Farbe wird separat gesetzt, siehe CardColors)."""

    color: str | None = None


class CardColors(BaseModel):
    """Kartenfarbe für mehrere Personen einer Ansicht setzen; None entfernt sie."""

    model_config = ConfigDict(extra="forbid")
    person_ids: list[int]
    color: HexColor | None


class ViewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    style: StyleId
    collapse: Collapse
    background_url: str | None = None
    background_opacity: float = 0.4


class ViewDetail(ViewOut):
    positions: list[PositionOut] = []
    texts: list["TextOut"] = []


class ViewCreate(BaseModel):
    name: ViewName
    style: StyleId = "classic"
    # Positionen und Klapp-Zustand dieser Ansicht übernehmen (Duplizieren).
    copy_from: int | None = None


class ViewUpdate(BaseModel):
    """Nur die angegebenen Felder werden geändert."""

    name: ViewName | None = None
    style: StyleId | None = None
    collapse: Collapse | None = None
    background_opacity: Annotated[float, Field(gt=0, le=1)] | None = None


TextSize = Literal["small", "medium", "large"]
TextAlign = Literal["left", "center", "right"]
FreeText = Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class TextIn(BaseModel):
    """Freier Text einer Ansicht; Zeilenumbrüche bleiben erhalten."""

    x: Coordinate
    y: Coordinate
    text: FreeText
    size: TextSize = "medium"
    bold: bool = False
    italic: bool = False
    color: HexColor | None = None
    framed: bool = False
    align: TextAlign = "left"

    @model_validator(mode="after")
    def _not_blank(self) -> "TextIn":
        if not self.text.strip():
            raise ValueError("Der Text darf nicht leer sein.")
        return self


class TextOut(TextIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


ViewDetail.model_rebuild()  # Vorwärtsverweis auf TextOut


class TreeInfoOut(BaseModel):
    """Ein Stammbaum in der Auswahl (Plan 10). Nicht verwechseln mit TreeOut (/api/tree)."""

    id: str
    name: str
    current: bool  # gerade geöffnet


class GedcomReportOut(BaseModel):
    """Importbericht (Plan 12) – siehe services/gedcom_import.ImportReport."""

    persons: int
    families: int
    encoding: str
    source: str | None
    in_notes: dict[str, int]  # Art → Anzahl Zeilen in den Anmerkungen
    dates: list[str]  # unlesbare Daten (stehen in den Anmerkungen)
    not_imported: list[str]  # z. B. Fotos, die nicht gingen (mit Grund)
    problems: list[str]  # Fehler in der Datei
    photos: int  # übernommene Fotos (Plan 14)
    sources: int = 0  # übernommene Quellen (Plan 18)
    citations: int = 0  # übernommene Belege
    scans: int = 0  # übernommene Scans zu Belegen
    tasks: int = 0  # übernommene Rechercheaufgaben (Plan 20)


class GedcomImportOut(BaseModel):
    tree: TreeInfoOut
    report: GedcomReportOut


class TreeNameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Fachliche Prüfung (1–60 Zeichen nach trim, eindeutig) in trees.validate_name – hier nur
    # eine grobe Obergrenze gegen riesige Eingaben.
    name: Annotated[str, Field(max_length=500)]


# --- Quellen und Belege (Plan 18) ------------------------------------------------------
PersonFact = Literal["general", "name", "birth", "death", "occupation"]
FamilyFact = Literal["general", "marriage", "end"]
PERSON_FACTS: tuple[str, ...] = PersonFact.__args__
FAMILY_FACTS: tuple[str, ...] = FamilyFact.__args__

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
LongText = Annotated[str, StringConstraints(max_length=5000)]


def _blank_to_none(value: str | None) -> str | None:
    return value if value and value.strip() else None


class SourceIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    author: ShortText | None = None
    repository: ShortText | None = None
    call_number: ShortText | None = None
    url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
    note: LongText | None = None

    @field_validator("author", "repository", "call_number", "url", "note")
    @classmethod
    def _empty(cls, value: str | None) -> str | None:
        return _blank_to_none(value)

    @field_validator("url")
    @classmethod
    def _http_only(cls, value: str | None) -> str | None:
        # Nur Webadressen: kein javascript:, file: o. Ä. – der Link wird in der App anklickbar.
        if value is not None and not value.casefold().startswith(("http://", "https://")):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return value


class SourceOut(SourceIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uses: int = 0


class CitationIn(BaseModel):
    source_id: int
    person_id: int | None = None
    family_id: int | None = None
    fact: str
    page: ShortText | None = None
    note: LongText | None = None

    @field_validator("page", "note")
    @classmethod
    def _empty(cls, value: str | None) -> str | None:
        return _blank_to_none(value)

    @model_validator(mode="after")
    def _owner_and_fact(self) -> "CitationIn":
        if (self.person_id is None) == (self.family_id is None):
            raise ValueError("Ein Beleg gehört zu genau einer Person oder einer Familie.")
        allowed = PERSON_FACTS if self.person_id is not None else FAMILY_FACTS
        if self.fact not in allowed:
            raise ValueError(f"Unbekannte Angabe „{self.fact}“.")
        return self


class CitationImageOut(BaseModel):
    id: int
    url: str
    thumb_url: str


class CitationOut(CitationIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_title: str = ""
    images: list[CitationImageOut] = []


class SourceUse(BaseModel):
    citation_id: int
    person_id: int | None
    family_id: int | None
    fact: str
    page: str | None
    owner_name: str


# --- Orte (Plan 19) ---------------------------------------------------------------------
PlaceFact = Literal["birth", "death", "marriage"]


class PlaceIn(BaseModel):
    name: Annotated[str, BeforeValidator(_place_text), StringConstraints(max_length=200)]
    parish: ShortText | None = None  # Kirchengemeinde
    latitude: Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)] | None = None
    longitude: Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)] | None = None
    note: LongText | None = None

    @field_validator("parish", "note")
    @classmethod
    def _empty(cls, value: str | None) -> str | None:
        return _blank_to_none(value)

    @model_validator(mode="after")
    def _both_coordinates(self) -> "PlaceIn":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Breite und Länge nur gemeinsam angeben.")
        return self


class PlaceOut(PlaceIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uses: int = 0


class PlaceUse(BaseModel):
    """Eine Verwendung eines Orts: Geburt/Tod einer Person oder Heirat einer Familie."""

    person_id: int | None
    family_id: int | None
    fact: PlaceFact
    owner_name: str


class PlaceMerge(BaseModel):
    into: int  # Zielort; der Ort aus der Adresse geht darin auf


# --- Rechercheaufgaben (Plan 20) ---------------------------------------------------------
Priority = Literal["high", "normal", "low"]


class ResearchTaskIn(BaseModel):
    """Ohne person_id: allgemeine Aufgabe. `done_at` setzt nur das Programm."""

    person_id: int | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    done: bool = False
    location: ShortText | None = None  # „wo suchen“
    priority: Priority = "normal"
    note: LongText | None = None

    @field_validator("location", "note")
    @classmethod
    def _empty(cls, value: str | None) -> str | None:
        return _blank_to_none(value)


class ResearchTaskOut(ResearchTaskIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    done_at: date | None = None
    created_at: datetime
    person_name: str | None = None

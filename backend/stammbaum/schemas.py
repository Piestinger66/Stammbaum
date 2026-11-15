"""Ein- und Ausgabemodelle der API (Pydantic). Werden auch von services/ und seed.py genutzt."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from stammbaum.domain.fuzzy_date import FuzzyDate

Sex = Literal["M", "F", "X", "U"]
FamilyKind = Literal["marriage", "partnership", "unknown"]
ChildRelation = Literal["birth", "adopted", "foster"]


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
    birth_place: str | None = None
    death_date: FuzzyDate | None = None
    death_place: str | None = None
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
    warnings: list[WarningOut] = []
    # Berechnet (api/persons.py); bewusst nicht in PersonIn → normales Speichern lässt das Foto
    # unangetastet. Upload/Löschen laufen über /api/persons/{id}/photo.
    photo_url: str | None = None
    photo_crop: PhotoCrop | None = None


class ChildLink(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    child_id: int
    relation: ChildRelation = "birth"


class FamilyIn(BaseModel):
    partner1_id: int | None = None
    partner2_id: int | None = None
    kind: FamilyKind = "unknown"
    marriage_date: FuzzyDate | None = None
    marriage_place: str | None = None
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
    warnings: list[WarningOut] = []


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


class GedcomImportOut(BaseModel):
    tree: TreeInfoOut
    report: GedcomReportOut


class TreeNameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Fachliche Prüfung (1–60 Zeichen nach trim, eindeutig) in trees.validate_name – hier nur
    # eine grobe Obergrenze gegen riesige Eingaben.
    name: Annotated[str, Field(max_length=500)]

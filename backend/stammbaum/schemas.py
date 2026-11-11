"""Ein- und Ausgabemodelle der API (Pydantic). Werden auch von services/ und seed.py genutzt."""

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
    """Gewählte Darstellung und – je Darstellung – nur die vom Standard abweichenden Farben."""

    style: StyleId = "classic"
    colors: dict[StyleId, dict[ColorSlot, HexColor]] = {}

    @model_validator(mode="after")
    def _drop_empty(self) -> "Appearance":
        self.colors = {style: slots for style, slots in self.colors.items() if slots}
        return self

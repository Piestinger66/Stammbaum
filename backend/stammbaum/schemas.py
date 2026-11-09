"""Ein- und Ausgabemodelle der API (Pydantic). Werden auch von services/ und seed.py genutzt."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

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


class PersonOut(PersonIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    warnings: list[WarningOut] = []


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

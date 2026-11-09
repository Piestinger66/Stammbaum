"""Eigener Spaltentyp: speichert ein FuzzyDate als JSON."""

from typing import Any

from sqlalchemy import JSON
from sqlalchemy.types import TypeDecorator

from stammbaum.domain.fuzzy_date import FuzzyDate


class FuzzyDateType(TypeDecorator[FuzzyDate]):
    impl = JSON
    cache_ok = True

    def __init__(self, none_as_null: bool = True, **kwargs: Any) -> None:
        # none_as_null: Python-None wird als SQL-NULL gespeichert, nicht als JSON "null".
        # Parameter bleibt erhalten, weil Alembic ihn in Migrationen mitschreibt.
        super().__init__(none_as_null=none_as_null, **kwargs)

    def process_bind_param(self, value: FuzzyDate | None, dialect: Any) -> Any:
        if value is None:
            return None
        return value.model_dump(mode="json", exclude_none=True)

    def process_result_value(self, value: Any, dialect: Any) -> FuzzyDate | None:
        if value is None:
            return None
        return FuzzyDate.model_validate(value)

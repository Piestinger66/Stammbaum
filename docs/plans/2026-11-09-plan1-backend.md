# Plan 1: Grundlage + Backend-MVP – Umsetzungsplan

> **Für ausführende Agenten:** Mit `executing-plans` umsetzen. Schritte sind Checkboxen (`- [ ]`) und
> werden beim Abarbeiten abgehakt. **Commits nur nach Freigabe durch den Nutzer** (siehe CLAUDE.md) –
> die Commit-Schritte unten sind Vorschläge für sinnvolle Commit-Punkte.

**Ziel:** Ein lauffähiges, getestetes Backend: Personen und Familien per HTTP-API verwalten,
Plausibilitätsprüfung, Gesamtbaum abrufen, GEDCOM-5.5.1-Export, Datensicherung, Testdaten.

**Architektur:** FastAPI + SQLAlchemy 2 + SQLite, Migrationen per Alembic. Reine Fachlogik
(unscharfe Daten, Regeln) liegt in `domain/` ohne Abhängigkeit zu DB oder Web. `services/`
verbindet Fachlogik und Datenbank, `api/` ist eine dünne HTTP-Schicht darüber.
Hintergrund und Begründungen: [docs/design.md](../design.md).

**Tech-Stack:** Python ≥ 3.12 (installiert: 3.14), uv, FastAPI, Uvicorn, SQLAlchemy 2, Alembic,
Pydantic 2, pytest, httpx (für den TestClient), ruff.

**Nicht in diesem Plan:** Frontend-Setup, Layout-Spike und Ansichten → Plan 2 (wird nach diesem Plan
geschrieben, weil er vom Ergebnis des Layout-Spikes abhängt).

**Konventionen:** Bezeichner im Code englisch, Kommentare/Docstrings und Fehlermeldungen deutsch.
Alle Befehle werden – sofern nicht anders angegeben – im Verzeichnis `backend/` ausgeführt.

---

## Dateistruktur (Ergebnis dieses Plans)

```
Stammbaum/
├── .gitignore, LICENSE, README.md
├── data/                          # (gitignored) Datenbank + Sicherungen
├── seed/testfamilie.json          # 20 fiktive Personen, 4 Generationen
└── backend/
    ├── pyproject.toml, uv.lock, alembic.ini
    ├── migrations/                # Alembic (env.py, script.py.mako, versions/)
    ├── stammbaum/
    │   ├── __init__.py            # Version
    │   ├── __main__.py            # Start: uv run python -m stammbaum
    │   ├── config.py              # Pfade, Host/Port
    │   ├── errors.py              # NotFoundError, DomainError
    │   ├── schemas.py             # Pydantic-Ein-/Ausgabemodelle
    │   ├── main.py                # create_app()
    │   ├── seed.py                # Testdaten laden
    │   ├── domain/
    │   │   ├── fuzzy_date.py      # PartialDate, FuzzyDate, definitely_before
    │   │   └── rules.py           # Plausibilitätsregeln, Zyklusprüfung
    │   ├── db/
    │   │   ├── types.py           # FuzzyDateType (JSON-Spalte)
    │   │   ├── models.py          # Person, Family, FamilyChild
    │   │   ├── session.py         # Engine mit Fremdschlüssel-Prüfung
    │   │   └── migrate.py         # upgrade_to_head()
    │   ├── services/
    │   │   ├── persons.py, families.py, warnings.py
    │   │   ├── gedcom_dates.py, gedcom_export.py
    │   │   └── backup.py
    │   └── api/
    │       ├── deps.py            # Session-Dependency
    │       ├── persons.py, families.py, tree.py, files.py
    └── tests/                     # pytest
```

---

## Chunk 1: Grundlage

### Task 1: Werkzeuge und Repo-Grundlage

**Files:**
- Create: `.gitignore`, `LICENSE`, `README.md` (im Projektwurzelverzeichnis)

- [ ] **Step 1: uv installieren (Rückfrage beim Nutzer – Software-Installation)**

Run (PowerShell): `winget install --id astral-sh.uv -e`
Danach neues Terminal öffnen, prüfen: `uv --version` → Ausgabe `uv 0.x.y`

- [ ] **Step 2: `.gitignore` anlegen**

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/

# Daten – niemals Echtdaten ins Repository!
data/
*.db

# Node / Frontend
node_modules/
frontend/dist/

# Editor / Betriebssystem
.vscode/
.idea/
Thumbs.db
.DS_Store
```

- [ ] **Step 3: `LICENSE` (MIT) anlegen**

```text
MIT License

Copyright (c) 2026 Piestinger66

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 4: `README.md` anlegen**

```markdown
# Stammbaum

Lokale App zum Erfassen, Verwalten und Darstellen eines Familienstammbaums.
Läuft komplett auf dem eigenen Rechner (Server + Datenbank), Bedienung im Browser.

- Entscheidungen und Architektur: [docs/design.md](docs/design.md)
- Funktionsumfang und Fortschritt: [ROADMAP.md](ROADMAP.md)

## Entwicklung

Voraussetzung: [uv](https://docs.astral.sh/uv/)

    cd backend
    uv sync                              # Abhängigkeiten installieren
    uv run pytest                        # Tests
    uv run python -m stammbaum.seed      # Testdaten laden
    uv run python -m stammbaum           # Server starten → http://127.0.0.1:8000/docs

## Bekannte Grenzen

Die App hat **keine Anmeldung** und lauscht nur auf `127.0.0.1`. Sie darf in dieser Form
nicht auf einem öffentlich erreichbaren Server betrieben werden.

## Lizenz

MIT – siehe [LICENSE](LICENSE).
```

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add .gitignore LICENSE README.md Stammbaum_Ideen.md ROADMAP.md docs/
git commit -m "chore: Projektgrundlage mit Lizenz, README, Design und Roadmap"
```

---

### Task 2: Backend-Gerüst

**Files:**
- Create: `backend/pyproject.toml`, `backend/stammbaum/__init__.py`
- Test: `backend/tests/test_smoke.py`

- [ ] **Step 1: `backend/pyproject.toml` anlegen**

```toml
[project]
name = "stammbaum"
version = "0.1.0"
description = "Lokale App zur Verwaltung eines Familienstammbaums"
requires-python = ">=3.12"
license = "MIT"
dependencies = [
    "fastapi>=0.115",
    "uvicorn>=0.32",
    "sqlalchemy>=2.0",
    "alembic>=1.14",
    "pydantic>=2.9",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "httpx>=0.27",
    "ruff>=0.8",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["stammbaum"]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

- [ ] **Step 2: Failing Test schreiben** – `backend/tests/test_smoke.py`

```python
import stammbaum


def test_package_has_version():
    assert stammbaum.__version__ == "0.1.0"
```

- [ ] **Step 3: Abhängigkeiten installieren und Test laufen lassen**

Run: `uv sync` dann `uv run pytest tests/test_smoke.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum'` bzw. fehlendes `__version__`)

- [ ] **Step 4: `backend/stammbaum/__init__.py` anlegen**

```python
"""Stammbaum – lokale App zur Verwaltung eines Familienstammbaums."""

__version__ = "0.1.0"
```

- [ ] **Step 5: Test erneut laufen lassen**

Run: `uv sync` dann `uv run pytest -v`
Expected: 1 passed

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add backend/pyproject.toml backend/uv.lock backend/stammbaum/__init__.py backend/tests/test_smoke.py
git commit -m "chore: Backend-Grundgerüst mit uv und pytest"
```

---

## Chunk 2: Fachlogik (`domain/`)

### Task 3: Unscharfes Datum

**Files:**
- Create: `backend/stammbaum/domain/__init__.py` (leer), `backend/stammbaum/domain/fuzzy_date.py`
- Test: `backend/tests/test_fuzzy_date.py`

- [ ] **Step 1: Failing Tests schreiben** – `backend/tests/test_fuzzy_date.py`

```python
import pytest
from pydantic import ValidationError

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier, definitely_before


def fd(qualifier="exact", year=1890, month=None, day=None, year2=None):
    """Hilfsfunktion für knappe Testdaten."""
    date2 = PartialDate(year=year2) if year2 is not None else None
    return FuzzyDate(
        qualifier=qualifier, date1=PartialDate(year=year, month=month, day=day), date2=date2
    )


class TestPartialDate:
    def test_year_only_spans_whole_year(self):
        d = PartialDate(year=1890)
        assert d.earliest_key() == 18900101
        assert d.latest_key() == 18901231

    def test_month_spans_whole_month_including_leap_day(self):
        d = PartialDate(year=1928, month=2)
        assert d.earliest_key() == 19280201
        assert d.latest_key() == 19280229

    def test_full_date_is_single_day(self):
        d = PartialDate(year=1919, month=5, day=2)
        assert d.earliest_key() == d.latest_key() == 19190502

    def test_day_without_month_is_rejected(self):
        with pytest.raises(ValidationError):
            PartialDate(year=1890, day=3)

    def test_non_existing_day_is_rejected(self):
        with pytest.raises(ValidationError):
            PartialDate(year=1927, month=2, day=29)


class TestFuzzyDate:
    def test_between_requires_second_date(self):
        with pytest.raises(ValidationError):
            fd("between", 1918)

    def test_second_date_only_allowed_for_between(self):
        with pytest.raises(ValidationError):
            fd("about", 1918, year2=1921)

    def test_between_rejects_reversed_range(self):
        with pytest.raises(ValidationError):
            fd("between", 1921, year2=1918)

    def test_exact_range(self):
        d = fd("exact", 1890)
        assert (d.earliest_key(), d.latest_key()) == (18900101, 18901231)

    def test_about_widens_range_by_tolerance(self):
        d = fd("about", 1890)
        assert (d.earliest_key(), d.latest_key()) == (18850101, 18951231)

    def test_before_has_open_start(self):
        d = fd("before", 1920)
        assert (d.earliest_key(), d.latest_key()) == (None, 19200101)

    def test_after_has_open_end(self):
        d = fd("after", 1924)
        assert (d.earliest_key(), d.latest_key()) == (19241231, None)

    def test_between_range(self):
        d = fd("between", 1918, year2=1921)
        assert (d.earliest_key(), d.latest_key()) == (19180101, 19211231)

    def test_sort_key_uses_first_date(self):
        assert fd("about", 1890).sort_key() == 18900101

    def test_qualifier_accepts_string(self):
        assert fd("about").qualifier is Qualifier.ABOUT

    def test_json_roundtrip(self):
        d = fd("between", 1918, year2=1921)
        assert FuzzyDate.model_validate(d.model_dump(mode="json")) == d


class TestDefinitelyBefore:
    def test_clearly_earlier(self):
        assert definitely_before(fd(year=1889), fd(year=1890))

    def test_overlapping_ranges_are_not_definite(self):
        # "1890" und "1. Mai 1890" überlappen – keine sichere Reihenfolge.
        assert not definitely_before(fd(year=1890), fd(year=1890, month=5, day=1))
        assert not definitely_before(fd(year=1890, month=5, day=1), fd(year=1890))

    def test_open_ranges_are_not_definite(self):
        assert not definitely_before(fd("after", 1880), fd(year=1890))
        assert not definitely_before(fd(year=1890), fd("before", 1880))
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_fuzzy_date.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.domain'`)

- [ ] **Step 3: Implementierung** – `backend/stammbaum/domain/__init__.py` (leere Datei) und
`backend/stammbaum/domain/fuzzy_date.py`:

```python
"""Unscharfe Datumsangaben für genealogische Daten.

Ein FuzzyDate besteht aus einem Qualifier (exakt, um, vor, nach, zwischen) und einem oder
zwei Teildaten (PartialDate). Ein Teildatum kann nur ein Jahr, Jahr + Monat oder ein
vollständiges Datum enthalten.

Für Vergleiche werden Daten als ganze Zahl im Format JJJJMMTT kodiert ("Schlüssel").
Unvollständige Daten werden so zu Zeitspannen: "1890" entspricht 18900101 bis 18901231.
"""

from __future__ import annotations

import calendar
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

YEAR_KEY = 10_000
"""Ein Jahr im Schlüsselformat JJJJMMTT – eine Addition verschiebt um genau ein Jahr."""

ABOUT_TOLERANCE_YEARS = 5
"""Wie weit "um 1890" in jede Richtung ausgelegt wird (für Plausibilitätsprüfungen)."""


class Qualifier(StrEnum):
    EXACT = "exact"
    ABOUT = "about"
    BEFORE = "before"
    AFTER = "after"
    BETWEEN = "between"


class PartialDate(BaseModel):
    """Ein Datum, bei dem Monat und Tag fehlen dürfen."""

    model_config = ConfigDict(frozen=True)

    year: int = Field(ge=1, le=9999)
    month: int | None = Field(default=None, ge=1, le=12)
    day: int | None = Field(default=None, ge=1, le=31)

    @model_validator(mode="after")
    def _check_day(self) -> PartialDate:
        if self.day is None:
            return self
        if self.month is None:
            raise ValueError("Ein Tag ist nur zusammen mit einem Monat erlaubt.")
        last_day = calendar.monthrange(self.year, self.month)[1]
        if self.day > last_day:
            raise ValueError(f"Den {self.day}.{self.month}.{self.year} gibt es nicht.")
        return self

    def earliest_key(self) -> int:
        """Frühester möglicher Tag als Schlüssel."""
        return self.year * YEAR_KEY + (self.month or 1) * 100 + (self.day or 1)

    def latest_key(self) -> int:
        """Spätester möglicher Tag als Schlüssel."""
        month = self.month or 12
        day = self.day or calendar.monthrange(self.year, month)[1]
        return self.year * YEAR_KEY + month * 100 + day


class FuzzyDate(BaseModel):
    """Genealogisches Datum mit Unschärfe, z. B. "um 1890" oder "zwischen 1918 und 1921"."""

    model_config = ConfigDict(frozen=True)

    qualifier: Qualifier = Qualifier.EXACT
    date1: PartialDate
    date2: PartialDate | None = None

    @model_validator(mode="after")
    def _check_second_date(self) -> FuzzyDate:
        if self.qualifier is Qualifier.BETWEEN:
            if self.date2 is None:
                raise ValueError("'zwischen' erfordert ein zweites Datum.")
            if self.date2.latest_key() < self.date1.earliest_key():
                raise ValueError("Das zweite Datum liegt vor dem ersten.")
        elif self.date2 is not None:
            raise ValueError("Ein zweites Datum ist nur bei 'zwischen' erlaubt.")
        return self

    def sort_key(self) -> int:
        """Schlüssel zum Sortieren – bewusst einfach: frühester Tag des ersten Datums."""
        return self.date1.earliest_key()

    def earliest_key(self) -> int | None:
        """Frühester plausibler Tag; None = nach vorn offen ("vor 1920")."""
        match self.qualifier:
            case Qualifier.BEFORE:
                return None
            case Qualifier.AFTER:
                return self.date1.latest_key()
            case Qualifier.ABOUT:
                return self.date1.earliest_key() - ABOUT_TOLERANCE_YEARS * YEAR_KEY
            case _:
                return self.date1.earliest_key()

    def latest_key(self) -> int | None:
        """Spätester plausibler Tag; None = nach hinten offen ("nach 1924")."""
        match self.qualifier:
            case Qualifier.AFTER:
                return None
            case Qualifier.BEFORE:
                return self.date1.earliest_key()
            case Qualifier.ABOUT:
                return self.date1.latest_key() + ABOUT_TOLERANCE_YEARS * YEAR_KEY
            case Qualifier.BETWEEN:
                assert self.date2 is not None  # durch den Validator garantiert
                return self.date2.latest_key()
            case _:
                return self.date1.latest_key()


def definitely_before(a: FuzzyDate, b: FuzzyDate) -> bool:
    """True nur, wenn a sicher vor b liegt – egal, wie die Unschärfe aufgelöst wird."""
    a_latest = a.latest_key()
    b_earliest = b.earliest_key()
    return a_latest is not None and b_earliest is not None and a_latest < b_earliest
```

- [ ] **Step 4: Tests laufen lassen**

Run: `uv run pytest tests/test_fuzzy_date.py -v`
Expected: alle PASS

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/domain backend/tests/test_fuzzy_date.py
git commit -m "feat: Datentyp für unscharfe Datumsangaben"
```

---

### Task 4: Plausibilitätsregeln und Zyklusprüfung

**Files:**
- Create: `backend/stammbaum/domain/rules.py`
- Test: `backend/tests/test_rules.py`

- [ ] **Step 1: Failing Tests schreiben** – `backend/tests/test_rules.py`

```python
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.domain.rules import check_life_dates, check_parent_child, would_create_cycle


def fd(year, qualifier="exact"):
    return FuzzyDate(qualifier=qualifier, date1=PartialDate(year=year))


class TestLifeDates:
    def test_death_before_birth_warns(self):
        warnings = check_life_dates(birth=fd(1900), death=fd(1899))
        assert [w.code for w in warnings] == ["death_before_birth"]

    def test_normal_life_is_fine(self):
        assert check_life_dates(birth=fd(1900), death=fd(1970)) == []

    def test_missing_dates_are_fine(self):
        assert check_life_dates(birth=None, death=fd(1970)) == []
        assert check_life_dates(birth=fd(1900), death=None) == []


class TestParentChild:
    def test_parent_younger_than_twelve_warns(self):
        warnings = check_parent_child(fd(1900), fd(1905), "Johann", "Karl")
        assert [w.code for w in warnings] == ["parent_too_young"]
        assert "Johann" in warnings[0].message and "Karl" in warnings[0].message

    def test_plausible_age_is_fine(self):
        assert check_parent_child(fd(1900), fd(1925)) == []

    def test_fuzzy_parent_date_gives_benefit_of_doubt(self):
        # "um 1900" kann bis 1895 zurückreichen → Geburt 1910 ist möglich.
        assert check_parent_child(fd(1900, "about"), fd(1910)) == []

    def test_child_before_parent_warns(self):
        assert check_parent_child(fd(1900), fd(1890, "before"))

    def test_open_child_date_is_fine(self):
        assert check_parent_child(fd(1900), fd(1905, "after")) == []

    def test_missing_dates_are_fine(self):
        assert check_parent_child(None, fd(1905)) == []


class TestCycle:
    # Stammbaum: 1 ist Elternteil von 2, 2 ist Elternteil von 3.
    PARENTS = {3: [2], 2: [1], 1: []}

    def parents_of(self, person_id):
        return self.PARENTS.get(person_id, [])

    def test_ancestor_as_child_is_cycle(self):
        # 1 als Kind von 3 → 1 wäre sein eigener Urenkel.
        assert would_create_cycle(child_id=1, parent_ids=[3], parents_of=self.parents_of)

    def test_self_as_child_is_cycle(self):
        assert would_create_cycle(child_id=2, parent_ids=[2], parents_of=self.parents_of)

    def test_unrelated_child_is_fine(self):
        assert not would_create_cycle(child_id=4, parent_ids=[3], parents_of=self.parents_of)
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_rules.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.domain.rules'`)

- [ ] **Step 3: Implementierung** – `backend/stammbaum/domain/rules.py`

```python
"""Plausibilitätsregeln für genealogische Daten.

Grundsatz (siehe docs/design.md): Harte Fehler nur bei echten Unmöglichkeiten (Zyklen).
Alles nur Unplausible wird als Warnung gemeldet – ein fehlerhafter Kirchenbucheintrag
soll sich zunächst so erfassen lassen, wie er dasteht.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from stammbaum.domain.fuzzy_date import YEAR_KEY, FuzzyDate, definitely_before

MIN_PARENT_AGE_YEARS = 12


@dataclass(frozen=True)
class PlausibilityWarning:
    code: str
    message: str


def check_life_dates(
    birth: FuzzyDate | None, death: FuzzyDate | None
) -> list[PlausibilityWarning]:
    """Warnt, wenn der Tod sicher vor der Geburt liegt."""
    if birth is not None and death is not None and definitely_before(death, birth):
        return [
            PlausibilityWarning(
                "death_before_birth", "Das Sterbedatum liegt vor dem Geburtsdatum."
            )
        ]
    return []


def check_parent_child(
    parent_birth: FuzzyDate | None,
    child_birth: FuzzyDate | None,
    parent_label: str = "Elternteil",
    child_label: str = "Kind",
) -> list[PlausibilityWarning]:
    """Warnt, wenn das Elternteil bei der Geburt des Kindes sicher jünger als 12 Jahre war."""
    if parent_birth is None or child_birth is None:
        return []
    parent_earliest = parent_birth.earliest_key()
    child_latest = child_birth.latest_key()
    if parent_earliest is None or child_latest is None:
        return []  # offene Zeitspanne → keine sichere Aussage möglich
    if child_latest < parent_earliest + MIN_PARENT_AGE_YEARS * YEAR_KEY:
        return [
            PlausibilityWarning(
                "parent_too_young",
                f"{parent_label} wäre bei der Geburt von {child_label} "
                f"jünger als {MIN_PARENT_AGE_YEARS} Jahre.",
            )
        ]
    return []


def would_create_cycle(
    child_id: int,
    parent_ids: Iterable[int],
    parents_of: Callable[[int], Iterable[int]],
) -> bool:
    """Prüft, ob child_id ein (künftiges) Elternteil selbst oder dessen Vorfahre ist.

    Dann würde die Person zu ihrem eigenen Vorfahren – das ist unmöglich.
    Durchläuft die Vorfahren aller künftigen Eltern (Tiefensuche).
    """
    stack = list(parent_ids)
    seen: set[int] = set()
    while stack:
        current = stack.pop()
        if current == child_id:
            return True
        if current in seen:
            continue
        seen.add(current)
        stack.extend(parents_of(current))
    return False
```

- [ ] **Step 4: Tests laufen lassen**

Run: `uv run pytest tests/test_rules.py -v`
Expected: alle PASS

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/domain/rules.py backend/tests/test_rules.py
git commit -m "feat: Plausibilitätsregeln und Zyklusprüfung"
```

---

### Task 5: GEDCOM-Datumsformat

**Files:**
- Create: `backend/stammbaum/services/__init__.py` (leer), `backend/stammbaum/services/gedcom_dates.py`
- Test: `backend/tests/test_gedcom_dates.py`

- [ ] **Step 1: Failing Tests schreiben** – `backend/tests/test_gedcom_dates.py`

```python
import pytest

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.gedcom_dates import format_gedcom_date


@pytest.mark.parametrize(
    ("qualifier", "date1", "date2", "expected"),
    [
        ("exact", (1890, 3, 12), None, "12 MAR 1890"),
        ("exact", (1890, 3, None), None, "MAR 1890"),
        ("exact", (1890, None, None), None, "1890"),
        ("about", (1890, None, None), None, "ABT 1890"),
        ("before", (1920, None, None), None, "BEF 1920"),
        ("after", (1924, None, None), None, "AFT 1924"),
        ("between", (1918, None, None), (1921, None, None), "BET 1918 AND 1921"),
    ],
)
def test_format_gedcom_date(qualifier, date1, date2, expected):
    def partial(parts):
        year, month, day = parts
        return PartialDate(year=year, month=month, day=day)

    date = FuzzyDate(
        qualifier=qualifier, date1=partial(date1), date2=partial(date2) if date2 else None
    )
    assert format_gedcom_date(date) == expected
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_gedcom_dates.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: Implementierung** – `backend/stammbaum/services/__init__.py` (leer) und
`backend/stammbaum/services/gedcom_dates.py`:

```python
"""Formatierung von FuzzyDate im GEDCOM-Datumsformat (z. B. "ABT 1890", "12 MAR 1890")."""

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")

PREFIXES = {
    Qualifier.EXACT: "",
    Qualifier.ABOUT: "ABT ",
    Qualifier.BEFORE: "BEF ",
    Qualifier.AFTER: "AFT ",
}


def _format_partial(date: PartialDate) -> str:
    parts: list[str] = []
    if date.day is not None:
        parts.append(str(date.day))
    if date.month is not None:
        parts.append(MONTHS[date.month - 1])
    parts.append(str(date.year))
    return " ".join(parts)


def format_gedcom_date(date: FuzzyDate) -> str:
    if date.qualifier is Qualifier.BETWEEN:
        assert date.date2 is not None  # durch FuzzyDate-Validator garantiert
        return f"BET {_format_partial(date.date1)} AND {_format_partial(date.date2)}"
    return PREFIXES[date.qualifier] + _format_partial(date.date1)
```

- [ ] **Step 4: Tests laufen lassen**

Run: `uv run pytest tests/test_gedcom_dates.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/services backend/tests/test_gedcom_dates.py
git commit -m "feat: GEDCOM-Datumsformatierung"
```

---

## Chunk 3: Datenbank

### Task 6: Konfiguration, Modelle, Session

**Files:**
- Create: `backend/stammbaum/config.py`, `backend/stammbaum/db/__init__.py` (leer),
  `backend/stammbaum/db/types.py`, `backend/stammbaum/db/models.py`, `backend/stammbaum/db/session.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: Failing Tests schreiben** – `backend/tests/test_models.py`

```python
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import FlushError

from stammbaum.db.models import Base, Family, FamilyChild, Person
from stammbaum.db.session import make_engine
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate


@pytest.fixture
def db(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_fuzzy_date_roundtrip(db):
    birth = FuzzyDate(qualifier="about", date1=PartialDate(year=1890))
    db.add(Person(given_names="Johann", surname="Berger", birth_date=birth))
    db.commit()
    db.expire_all()
    person = db.scalars(select(Person)).one()
    assert person.birth_date == birth
    assert person.death_date is None
    assert person.sex == "U"


def test_child_cannot_be_linked_twice(db):
    child = Person(given_names="Karl")
    family = Family()
    db.add_all([child, family])
    db.flush()
    db.add_all(
        [
            FamilyChild(family_id=family.id, child_id=child.id),
            FamilyChild(family_id=family.id, child_id=child.id),
        ]
    )
    # Je nach Situation meldet SQLAlchemy den Konflikt selbst (FlushError)
    # oder die Datenbank (IntegrityError) – beides heißt: abgelehnt.
    with pytest.raises((IntegrityError, FlushError)):
        db.flush()


def test_deleting_person_clears_partner_and_child_links(db):
    father = Person(given_names="Johann")
    child = Person(given_names="Karl")
    db.add_all([father, child])
    db.flush()
    family = Family(partner1_id=father.id, children=[FamilyChild(child_id=child.id)])
    db.add(family)
    db.commit()

    db.delete(father)
    db.delete(child)
    db.commit()

    family = db.scalars(select(Family)).one()
    assert family.partner1_id is None
    assert family.children == []
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_models.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.db'`)

- [ ] **Step 3: `backend/stammbaum/config.py`**

```python
"""Pfade und Netzwerk-Einstellungen."""

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"

# Nur lokal erreichbar – die App hat keine Anmeldung (siehe docs/design.md).
HOST = "127.0.0.1"
PORT = 8000


@dataclass(frozen=True)
class Settings:
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "stammbaum.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"


def load_settings() -> Settings:
    """Datenverzeichnis aus STAMMBAUM_DATA_DIR, sonst <Projekt>/data."""
    return Settings(data_dir=Path(os.environ.get("STAMMBAUM_DATA_DIR", DEFAULT_DATA_DIR)))
```

- [ ] **Step 4: `backend/stammbaum/db/types.py`**

```python
"""Eigener Spaltentyp: speichert ein FuzzyDate als JSON."""

from typing import Any

from sqlalchemy import JSON
from sqlalchemy.types import TypeDecorator

from stammbaum.domain.fuzzy_date import FuzzyDate


class FuzzyDateType(TypeDecorator[FuzzyDate]):
    impl = JSON
    cache_ok = True

    def __init__(self) -> None:
        # none_as_null: Python-None wird als SQL-NULL gespeichert, nicht als JSON "null".
        super().__init__(none_as_null=True)

    def process_bind_param(self, value: FuzzyDate | None, dialect: Any) -> Any:
        if value is None:
            return None
        return value.model_dump(mode="json", exclude_none=True)

    def process_result_value(self, value: Any, dialect: Any) -> FuzzyDate | None:
        if value is None:
            return None
        return FuzzyDate.model_validate(value)
```

- [ ] **Step 5: `backend/stammbaum/db/models.py`**

```python
"""Datenbankmodell – orientiert sich an GEDCOM (Person + Familie)."""

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from stammbaum.db.types import FuzzyDateType
from stammbaum.domain.fuzzy_date import FuzzyDate


class Base(DeclarativeBase):
    pass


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
    birth_place: Mapped[str | None] = mapped_column(String(200))
    death_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())
    death_place: Mapped[str | None] = mapped_column(String(200))
    occupation: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    photo_path: Mapped[str | None] = mapped_column(String(500))  # Nutzung ab Phase 2


class Family(Base):
    """Verbindung zweier Partner (beide optional) mit ihren Kindern – wie GEDCOM FAM."""

    __tablename__ = "family"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Wird ein Partner gelöscht, bleibt die Familie bestehen (Partner dann "unbekannt").
    partner1_id: Mapped[int | None] = mapped_column(
        ForeignKey("person.id", ondelete="SET NULL")
    )
    partner2_id: Mapped[int | None] = mapped_column(
        ForeignKey("person.id", ondelete="SET NULL")
    )
    kind: Mapped[str] = mapped_column(String(20), default="unknown")  # marriage|partnership|unknown
    marriage_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())
    marriage_place: Mapped[str | None] = mapped_column(String(200))
    end_date: Mapped[FuzzyDate | None] = mapped_column(FuzzyDateType())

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
```

- [ ] **Step 6: `backend/stammbaum/db/session.py`**

```python
"""Engine-Erzeugung für SQLite."""

from sqlalchemy import Engine, create_engine, event


def make_engine(url: str) -> Engine:
    engine = create_engine(url)

    # SQLite prüft Fremdschlüssel (inkl. ON DELETE) nur, wenn es pro Verbindung
    # ausdrücklich eingeschaltet wird.
    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine
```

- [ ] **Step 7: Tests laufen lassen**

Run: `uv run pytest tests/test_models.py -v`
Expected: 3 passed

- [ ] **Step 8: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/config.py backend/stammbaum/db backend/tests/test_models.py
git commit -m "feat: Datenbankmodell für Personen und Familien"
```

---

### Task 7: Migrationen mit Alembic

**Files:**
- Create: `backend/alembic.ini`, `backend/migrations/` (per `alembic init`), `backend/stammbaum/db/migrate.py`
- Modify: `backend/migrations/env.py` (ersetzen), `backend/migrations/script.py.mako`
- Test: `backend/tests/test_migrations.py`

- [ ] **Step 1: Failing Test schreiben** – `backend/tests/test_migrations.py`

```python
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Base
from stammbaum.db.session import make_engine


def test_migrations_match_models(tmp_path):
    """Schützt davor, Modelle zu ändern und die Migration zu vergessen."""
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    upgrade_to_head(url)
    engine = make_engine(url)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert diff == []
```

- [ ] **Step 2: Test laufen lassen**

Run: `uv run pytest tests/test_migrations.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.db.migrate'`)

- [ ] **Step 3: Alembic initialisieren**

Run: `uv run alembic init migrations`
Expected: legt `alembic.ini` und `migrations/` an.

In `backend/alembic.ini` die Zeile `sqlalchemy.url = driver://user:pass@localhost/dbname` **löschen**
(die URL kommt aus `stammbaum.config` bzw. wird programmatisch gesetzt).

- [ ] **Step 4: `backend/migrations/env.py` komplett ersetzen**

```python
"""Alembic-Umgebung. URL: aus der Alembic-Config (Tests/App) oder aus stammbaum.config."""

from logging.config import fileConfig

from alembic import context

from stammbaum.config import load_settings
from stammbaum.db.models import Base
from stammbaum.db.session import make_engine

config = context.config
if config.config_file_name is not None:
    # disable_existing_loggers=False: sonst schaltet Alembic die Logger von App/pytest ab.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    settings = load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings.db_url


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(_database_url())
    with engine.connect() as connection:
        # render_as_batch: SQLite kann Spalten nur per Tabellen-Neuaufbau ändern.
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 5: `backend/migrations/script.py.mako` ergänzen**

Direkt unter der Zeile `import sqlalchemy as sa` einfügen:

```python
import stammbaum.db.types
```

(Autogenerierte Migrationen referenzieren `stammbaum.db.types.FuzzyDateType()` – ohne Import schlagen sie fehl.)

- [ ] **Step 6: `backend/stammbaum/db/migrate.py`**

```python
"""Datenbank programmatisch auf den neuesten Stand bringen."""

from pathlib import Path

from alembic import command
from alembic.config import Config

BACKEND_DIR = Path(__file__).resolve().parents[2]


def upgrade_to_head(db_url: str) -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(config, "head")
```

- [ ] **Step 7: Erste Migration erzeugen**

Run: `uv run alembic revision --autogenerate -m "initial schema"`
Expected: neue Datei `migrations/versions/<id>_initial_schema.py` mit `create_table` für
`person`, `family`, `family_child`. Datei kurz sichten (Fremdschlüssel mit `ondelete`, JSON-Spalten
als `stammbaum.db.types.FuzzyDateType()`).

- [ ] **Step 8: Test laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS (inkl. `test_migrations_match_models`)

- [ ] **Step 9: Commit (nach Freigabe)**

```bash
git add backend/alembic.ini backend/migrations backend/stammbaum/db/migrate.py backend/tests/test_migrations.py
git commit -m "feat: Datenbankmigrationen mit Alembic"
```

---

## Chunk 4: Services und API

### Task 8: App-Gerüst, Fehlerbehandlung, Start

**Files:**
- Create: `backend/stammbaum/errors.py`, `backend/stammbaum/main.py`, `backend/stammbaum/__main__.py`,
  `backend/stammbaum/api/__init__.py` (leer), `backend/stammbaum/api/deps.py`
- Test: `backend/tests/conftest.py`, `backend/tests/test_app.py`

- [ ] **Step 1: Test-Fixtures** – `backend/tests/conftest.py`

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from stammbaum.config import Settings
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.main import create_app


@pytest.fixture
def settings(tmp_path):
    """Jeder Test bekommt ein eigenes, leeres Datenverzeichnis."""
    return Settings(data_dir=tmp_path)


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.engine.dispose()


@pytest.fixture
def make_person(client):
    """Legt eine Person über die API an und gibt ihre ID zurück."""

    def _make(given="Test", surname="Person", **fields):
        response = client.post(
            "/api/persons", json={"given_names": given, "surname": surname, **fields}
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return _make


@pytest.fixture
def session(settings):
    """Direkter Datenbankzugriff für Service-Tests."""
    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    with Session(engine) as db_session:
        yield db_session
    engine.dispose()
```

- [ ] **Step 2: Failing Tests** – `backend/tests/test_app.py`

```python
from stammbaum.config import HOST


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_server_only_listens_locally():
    # Sicherheitsrelevant: ohne Anmeldung darf die App nur lokal erreichbar sein.
    assert HOST == "127.0.0.1"


def test_database_file_is_created(client, settings):
    assert settings.db_path.exists()
```

- [ ] **Step 3: Tests laufen lassen**

Run: `uv run pytest tests/test_app.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.main'`)

- [ ] **Step 4: `backend/stammbaum/errors.py`**

```python
"""Fachliche Fehler – werden in main.py auf HTTP-Statuscodes abgebildet."""


class NotFoundError(Exception):
    def __init__(self, entity: str, entity_id: int) -> None:
        super().__init__(f"{entity} {entity_id} wurde nicht gefunden.")


class DomainError(Exception):
    """Fachlich unmögliche Eingabe, z. B. ein Zyklus im Stammbaum."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
```

- [ ] **Step 5: `backend/stammbaum/api/deps.py`**

```python
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
```

- [ ] **Step 6: `backend/stammbaum/main.py`**

```python
"""App-Fabrik: erzeugt die FastAPI-Anwendung für ein bestimmtes Datenverzeichnis."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker

from stammbaum.config import Settings, load_settings
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.errors import DomainError, NotFoundError


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    upgrade_to_head(settings.db_url)

    engine = make_engine(settings.db_url)
    app = FastAPI(title="Stammbaum")
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine)

    @app.exception_handler(NotFoundError)
    async def _not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": {"code": "not_found", "message": str(exc)}}
        )

    @app.exception_handler(DomainError)
    async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=422, content={"detail": {"code": exc.code, "message": exc.message}}
        )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
```

- [ ] **Step 7: `backend/stammbaum/__main__.py`**

```python
"""Start: uv run python -m stammbaum"""

import uvicorn

from stammbaum.config import HOST, PORT
from stammbaum.main import create_app


def main() -> None:
    uvicorn.run(create_app(), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
```

- [ ] **Step 8: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 9: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/errors.py backend/stammbaum/main.py backend/stammbaum/__main__.py backend/stammbaum/api backend/tests/conftest.py backend/tests/test_app.py
git commit -m "feat: App-Gerüst mit Fehlerbehandlung und lokalem Start"
```

---

### Task 9: Personen – Schemas, Service, API

**Files:**
- Create: `backend/stammbaum/schemas.py`, `backend/stammbaum/services/persons.py`, `backend/stammbaum/api/persons.py`
- Modify: `backend/stammbaum/main.py` (Router einbinden)
- Test: `backend/tests/test_api_persons.py`

- [ ] **Step 1: Failing Tests** – `backend/tests/test_api_persons.py`

```python
ABOUT_1890 = {"qualifier": "about", "date1": {"year": 1890}}


def test_create_person(client):
    response = client.post(
        "/api/persons",
        json={
            "given_names": "Johann",
            "surname": "Berger",
            "sex": "M",
            "birth_date": ABOUT_1890,
            "birth_place": "Hollenbach",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["given_names"] == "Johann"
    assert body["birth_date"]["qualifier"] == "about"
    assert body["birth_date"]["date1"]["year"] == 1890
    assert body["warnings"] == []


def test_invalid_date_is_rejected(client):
    response = client.post(
        "/api/persons",
        json={"given_names": "X", "birth_date": {"date1": {"year": 1927, "month": 2, "day": 29}}},
    )
    assert response.status_code == 422


def test_invalid_sex_is_rejected(client):
    assert client.post("/api/persons", json={"sex": "Q"}).status_code == 422


def test_get_unknown_person_returns_404(client):
    response = client.get("/api/persons/999")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_update_person_replaces_fields(client, make_person):
    person_id = make_person("Johann", "Berger", occupation="Landwirt")
    response = client.put(f"/api/persons/{person_id}", json={"given_names": "Johann Georg"})
    assert response.status_code == 200
    body = response.json()
    assert body["given_names"] == "Johann Georg"
    assert body["surname"] == ""  # PUT ersetzt den kompletten Datensatz
    assert body["occupation"] is None


def test_delete_person(client, make_person):
    person_id = make_person()
    assert client.delete(f"/api/persons/{person_id}").status_code == 204
    assert client.get(f"/api/persons/{person_id}").status_code == 404


def test_list_persons_ordered_by_id(client, make_person):
    first = make_person("A")
    second = make_person("B")
    ids = [p["id"] for p in client.get("/api/persons").json()]
    assert ids == [first, second]
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_api_persons.py -v`
Expected: FAIL (404 für `/api/persons`)

- [ ] **Step 3: `backend/stammbaum/schemas.py`** (enthält bereits die Familien-Schemas für Task 10)

```python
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
```

- [ ] **Step 4: `backend/stammbaum/services/persons.py`**

```python
"""Anlegen, Lesen, Ändern und Löschen von Personen."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Person
from stammbaum.errors import NotFoundError
from stammbaum.schemas import PersonIn


def _fields(data: PersonIn) -> dict[str, Any]:
    # Bewusst kein model_dump(): FuzzyDate soll als Objekt erhalten bleiben, nicht als dict.
    return {name: getattr(data, name) for name in PersonIn.model_fields}


def list_persons(session: Session) -> list[Person]:
    return list(session.scalars(select(Person).order_by(Person.id)))


def get_person(session: Session, person_id: int) -> Person:
    person = session.get(Person, person_id)
    if person is None:
        raise NotFoundError("Person", person_id)
    return person


def create_person(session: Session, data: PersonIn) -> Person:
    person = Person(**_fields(data))
    session.add(person)
    session.commit()
    return person


def update_person(session: Session, person_id: int, data: PersonIn) -> Person:
    person = get_person(session, person_id)
    for name, value in _fields(data).items():
        setattr(person, name, value)
    session.commit()
    return person


def delete_person(session: Session, person_id: int) -> None:
    """Löscht die Person. Die Datenbank entfernt sie aus Familien (ON DELETE)."""
    session.delete(get_person(session, person_id))
    session.commit()
```

- [ ] **Step 5: `backend/stammbaum/api/persons.py`**

```python
from fastapi import APIRouter
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Person
from stammbaum.schemas import PersonIn, PersonOut
from stammbaum.services import persons as service

router = APIRouter(prefix="/api/persons", tags=["Personen"])


def to_person_out(session: Session, person: Person) -> PersonOut:
    return PersonOut.model_validate(person)


@router.get("")
def list_persons(session: SessionDep) -> list[PersonOut]:
    return [to_person_out(session, p) for p in service.list_persons(session)]


@router.post("", status_code=201)
def create_person(data: PersonIn, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.create_person(session, data))


@router.get("/{person_id}")
def get_person(person_id: int, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.get_person(session, person_id))


@router.put("/{person_id}")
def update_person(person_id: int, data: PersonIn, session: SessionDep) -> PersonOut:
    return to_person_out(session, service.update_person(session, person_id, data))


@router.delete("/{person_id}", status_code=204)
def delete_person(person_id: int, session: SessionDep) -> None:
    service.delete_person(session, person_id)
```

- [ ] **Step 6: Router in `backend/stammbaum/main.py` einbinden**

Import ergänzen: `from stammbaum.api import persons` und in `create_app()` direkt vor
`return app` einfügen:

```python
    app.include_router(persons.router)
```

- [ ] **Step 7: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 8: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/schemas.py backend/stammbaum/services/persons.py backend/stammbaum/api/persons.py backend/stammbaum/main.py backend/tests/test_api_persons.py
git commit -m "feat: API für Personen"
```

---

### Task 10: Familien – Service mit Validierung, API

**Files:**
- Create: `backend/stammbaum/services/families.py`, `backend/stammbaum/api/families.py`
- Modify: `backend/stammbaum/main.py`
- Test: `backend/tests/test_api_families.py`

- [ ] **Step 1: Failing Tests** – `backend/tests/test_api_families.py`

```python
def create_family(client, **payload):
    return client.post("/api/families", json=payload)


def test_create_family_with_children(client, make_person):
    father, mother = make_person("Johann"), make_person("Maria")
    first, second = make_person("Karl"), make_person("Elisabeth")
    response = create_family(
        client,
        partner1_id=father,
        partner2_id=mother,
        kind="marriage",
        marriage_date={"date1": {"year": 1914, "month": 2, "day": 10}},
        children=[{"child_id": first}, {"child_id": second, "relation": "adopted"}],
    )
    assert response.status_code == 201
    body = response.json()
    assert body["kind"] == "marriage"
    assert body["children"] == [
        {"child_id": first, "relation": "birth"},
        {"child_id": second, "relation": "adopted"},
    ]


def test_same_partner_twice_is_rejected(client, make_person):
    person = make_person()
    assert create_family(client, partner1_id=person, partner2_id=person).status_code == 422


def test_duplicate_child_is_rejected(client, make_person):
    child = make_person()
    response = create_family(client, children=[{"child_id": child}, {"child_id": child}])
    assert response.status_code == 422


def test_unknown_person_is_rejected(client):
    response = create_family(client, partner1_id=999)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_person"


def test_ancestor_as_child_is_rejected(client, make_person):
    grandpa, father = make_person("Opa"), make_person("Vater")
    create_family(client, partner1_id=grandpa, children=[{"child_id": father}])
    response = create_family(client, partner1_id=father, children=[{"child_id": grandpa}])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "cycle"


def test_own_child_is_rejected(client, make_person):
    person = make_person()
    response = create_family(client, partner1_id=person, children=[{"child_id": person}])
    assert response.json()["detail"]["code"] == "cycle"


def test_update_replaces_children(client, make_person):
    father, a, b = make_person("Vater"), make_person("A"), make_person("B")
    family_id = create_family(client, partner1_id=father, children=[{"child_id": a}]).json()["id"]
    # Kind A bleibt (gleicher Schlüssel), B kommt dazu – darf keinen Schlüsselkonflikt auslösen.
    response = client.put(
        f"/api/families/{family_id}",
        json={"partner1_id": father, "children": [{"child_id": b}, {"child_id": a}]},
    )
    assert response.status_code == 200
    assert [c["child_id"] for c in response.json()["children"]] == [b, a]


def test_delete_family_keeps_persons(client, make_person):
    father = make_person()
    family_id = create_family(client, partner1_id=father).json()["id"]
    assert client.delete(f"/api/families/{family_id}").status_code == 204
    assert client.get(f"/api/families/{family_id}").status_code == 404
    assert client.get(f"/api/persons/{father}").status_code == 200


def test_deleting_person_updates_family(client, make_person):
    father, child = make_person("Vater"), make_person("Kind")
    family_id = create_family(
        client, partner1_id=father, children=[{"child_id": child}]
    ).json()["id"]
    client.delete(f"/api/persons/{father}")
    client.delete(f"/api/persons/{child}")
    body = client.get(f"/api/families/{family_id}").json()
    assert body["partner1_id"] is None
    assert body["children"] == []
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_api_families.py -v`
Expected: FAIL (404 für `/api/families`)

- [ ] **Step 3: `backend/stammbaum/services/families.py`**

```python
"""Familien verwalten – inkl. Prüfung auf unmögliche Verwandtschaften."""

from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.rules import would_create_cycle
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.schemas import FamilyIn

_SCALAR_FIELDS = (
    "partner1_id",
    "partner2_id",
    "kind",
    "marriage_date",
    "marriage_place",
    "end_date",
)


def parents_lookup(session: Session) -> Callable[[int], list[int]]:
    """Liefert eine Funktion: Person-ID → IDs ihrer Eltern (über alle Familien)."""

    def parents_of(person_id: int) -> list[int]:
        rows = session.execute(
            select(Family.partner1_id, Family.partner2_id)
            .join(FamilyChild, FamilyChild.family_id == Family.id)
            .where(FamilyChild.child_id == person_id)
        )
        return [pid for row in rows for pid in row if pid is not None]

    return parents_of


def _validate(session: Session, data: FamilyIn) -> None:
    """Harte Prüfungen vor dem Speichern. Wirft DomainError."""
    partner_ids = [pid for pid in (data.partner1_id, data.partner2_id) if pid is not None]
    for person_id in partner_ids + [link.child_id for link in data.children]:
        if session.get(Person, person_id) is None:
            raise DomainError("unknown_person", f"Person {person_id} existiert nicht.")

    parents_of = parents_lookup(session)
    for link in data.children:
        if would_create_cycle(link.child_id, partner_ids, parents_of):
            raise DomainError(
                "cycle", f"Person {link.child_id} wäre dadurch ihr eigener Vorfahre."
            )


def _apply(family: Family, data: FamilyIn) -> None:
    values: dict[str, Any] = {name: getattr(data, name) for name in _SCALAR_FIELDS}
    for name, value in values.items():
        setattr(family, name, value)
    family.children = [
        FamilyChild(child_id=link.child_id, relation=link.relation, position=index)
        for index, link in enumerate(data.children)
    ]


def list_families(session: Session) -> list[Family]:
    return list(session.scalars(select(Family).order_by(Family.id)))


def get_family(session: Session, family_id: int) -> Family:
    family = session.get(Family, family_id)
    if family is None:
        raise NotFoundError("Familie", family_id)
    return family


def create_family(session: Session, data: FamilyIn) -> Family:
    _validate(session, data)
    family = Family()
    _apply(family, data)
    session.add(family)
    session.commit()
    return family


def update_family(session: Session, family_id: int, data: FamilyIn) -> Family:
    family = get_family(session, family_id)
    _validate(session, data)
    # Alte Kind-Zeilen zuerst löschen: sonst kann SQLAlchemy die neuen Zeilen vor dem
    # Löschen der alten einfügen → Primärschlüssel-Konflikt bei unverändertem Kind.
    family.children.clear()
    session.flush()
    _apply(family, data)
    session.commit()
    return family


def delete_family(session: Session, family_id: int) -> None:
    session.delete(get_family(session, family_id))
    session.commit()
```

- [ ] **Step 4: `backend/stammbaum/api/families.py`**

```python
from fastapi import APIRouter
from sqlalchemy.orm import Session

from stammbaum.api.deps import SessionDep
from stammbaum.db.models import Family
from stammbaum.schemas import FamilyIn, FamilyOut
from stammbaum.services import families as service

router = APIRouter(prefix="/api/families", tags=["Familien"])


def to_family_out(session: Session, family: Family) -> FamilyOut:
    return FamilyOut.model_validate(family)


@router.get("")
def list_families(session: SessionDep) -> list[FamilyOut]:
    return [to_family_out(session, f) for f in service.list_families(session)]


@router.post("", status_code=201)
def create_family(data: FamilyIn, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.create_family(session, data))


@router.get("/{family_id}")
def get_family(family_id: int, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.get_family(session, family_id))


@router.put("/{family_id}")
def update_family(family_id: int, data: FamilyIn, session: SessionDep) -> FamilyOut:
    return to_family_out(session, service.update_family(session, family_id, data))


@router.delete("/{family_id}", status_code=204)
def delete_family(family_id: int, session: SessionDep) -> None:
    service.delete_family(session, family_id)
```

- [ ] **Step 5: Router in `main.py` einbinden**

Import erweitern zu `from stammbaum.api import families, persons` und vor `return app`:

```python
    app.include_router(families.router)
```

- [ ] **Step 6: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 7: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/services/families.py backend/stammbaum/api/families.py backend/stammbaum/main.py backend/tests/test_api_families.py
git commit -m "feat: API für Familien mit Zyklusprüfung"
```

---

### Task 11: Plausibilitätswarnungen in den Antworten

**Files:**
- Create: `backend/stammbaum/services/warnings.py`
- Modify: `backend/stammbaum/api/persons.py` (`to_person_out`), `backend/stammbaum/api/families.py` (`to_family_out`)
- Test: `backend/tests/test_warnings.py`

- [ ] **Step 1: Failing Tests** – `backend/tests/test_warnings.py`

```python
def year(y, qualifier="exact"):
    return {"qualifier": qualifier, "date1": {"year": y}}


def test_death_before_birth_is_reported(client):
    response = client.post(
        "/api/persons", json={"birth_date": year(1900), "death_date": year(1899)}
    )
    assert response.status_code == 201  # Warnung, kein Fehler
    assert [w["code"] for w in response.json()["warnings"]] == ["death_before_birth"]


def test_overlapping_fuzzy_dates_give_no_warning(client):
    response = client.post(
        "/api/persons",
        json={"birth_date": year(1890), "death_date": {"date1": {"year": 1890, "month": 5}}},
    )
    assert response.json()["warnings"] == []


def test_parent_too_young_on_family_and_both_persons(client, make_person):
    father = make_person("Vater", birth_date=year(1900))
    child = make_person("Kind", birth_date=year(1905))
    family = client.post(
        "/api/families", json={"partner1_id": father, "children": [{"child_id": child}]}
    ).json()
    assert [w["code"] for w in family["warnings"]] == ["parent_too_young"]

    for person_id in (father, child):
        warnings = client.get(f"/api/persons/{person_id}").json()["warnings"]
        assert [w["code"] for w in warnings] == ["parent_too_young"]


def test_unrelated_persons_get_no_family_warnings(client, make_person):
    make_person("Vater", birth_date=year(1900))
    other = make_person("Andere", birth_date=year(1905))
    assert client.get(f"/api/persons/{other}").json()["warnings"] == []
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_warnings.py -v`
Expected: FAIL (`warnings` ist leer)

- [ ] **Step 3: `backend/stammbaum/services/warnings.py`**

```python
"""Ermittelt Plausibilitätswarnungen für Personen und Familien."""

from collections.abc import Iterator

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.rules import PlausibilityWarning, check_life_dates, check_parent_child


def display_name(person: Person) -> str:
    name = f"{person.given_names or ''} {person.surname or ''}".strip()
    return name or f"Person {person.id}"


def _parent_child_pairs(session: Session, family: Family) -> Iterator[tuple[Person, Person]]:
    partners = [
        session.get(Person, pid)
        for pid in (family.partner1_id, family.partner2_id)
        if pid is not None
    ]
    for link in family.children:
        child = session.get(Person, link.child_id)
        for parent in partners:
            if parent is not None and child is not None:
                yield parent, child


def _pair_warnings(parent: Person, child: Person) -> list[PlausibilityWarning]:
    return check_parent_child(
        parent.birth_date, child.birth_date, display_name(parent), display_name(child)
    )


def family_warnings(session: Session, family: Family) -> list[PlausibilityWarning]:
    warnings: list[PlausibilityWarning] = []
    for parent, child in _parent_child_pairs(session, family):
        warnings += _pair_warnings(parent, child)
    return warnings


def person_warnings(session: Session, person: Person) -> list[PlausibilityWarning]:
    warnings = check_life_dates(person.birth_date, person.death_date)
    families = session.scalars(
        select(Family).where(
            or_(
                Family.partner1_id == person.id,
                Family.partner2_id == person.id,
                Family.children.any(FamilyChild.child_id == person.id),
            )
        )
    )
    for family in families:
        for parent, child in _parent_child_pairs(session, family):
            if person.id in (parent.id, child.id):
                warnings += _pair_warnings(parent, child)
    return warnings
```

- [ ] **Step 4: `to_person_out` in `backend/stammbaum/api/persons.py` ersetzen**

```python
def to_person_out(session: Session, person: Person) -> PersonOut:
    warnings = [WarningOut(code=w.code, message=w.message) for w in person_warnings(session, person)]
    return PersonOut.model_validate(person).model_copy(update={"warnings": warnings})
```

Imports ergänzen: `from stammbaum.schemas import PersonIn, PersonOut, WarningOut` und
`from stammbaum.services.warnings import person_warnings`.

- [ ] **Step 5: `to_family_out` in `backend/stammbaum/api/families.py` ersetzen**

```python
def to_family_out(session: Session, family: Family) -> FamilyOut:
    warnings = [WarningOut(code=w.code, message=w.message) for w in family_warnings(session, family)]
    return FamilyOut.model_validate(family).model_copy(update={"warnings": warnings})
```

Imports ergänzen: `from stammbaum.schemas import FamilyIn, FamilyOut, WarningOut` und
`from stammbaum.services.warnings import family_warnings`.

- [ ] **Step 6: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 7: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/services/warnings.py backend/stammbaum/api backend/tests/test_warnings.py
git commit -m "feat: Plausibilitätswarnungen für Personen und Familien"
```

---

### Task 12: Gesamtbaum-Endpunkt

**Files:**
- Create: `backend/stammbaum/api/tree.py`
- Modify: `backend/stammbaum/main.py`
- Test: `backend/tests/test_api_tree.py`

- [ ] **Step 1: Failing Test** – `backend/tests/test_api_tree.py`

```python
def test_tree_contains_all_persons_and_families(client, make_person):
    father, child = make_person("Vater"), make_person("Kind")
    client.post("/api/families", json={"partner1_id": father, "children": [{"child_id": child}]})

    body = client.get("/api/tree").json()
    assert [p["id"] for p in body["persons"]] == [father, child]
    assert len(body["families"]) == 1
    assert body["families"][0]["children"][0]["child_id"] == child


def test_empty_tree(client):
    assert client.get("/api/tree").json() == {"persons": [], "families": []}
```

- [ ] **Step 2: Test laufen lassen**

Run: `uv run pytest tests/test_api_tree.py -v`
Expected: FAIL (404)

- [ ] **Step 3: `backend/stammbaum/api/tree.py`**

```python
from fastapi import APIRouter

from stammbaum.api.deps import SessionDep
from stammbaum.api.families import to_family_out
from stammbaum.api.persons import to_person_out
from stammbaum.schemas import TreeOut
from stammbaum.services.families import list_families
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api/tree", tags=["Baum"])


@router.get("")
def get_tree(session: SessionDep) -> TreeOut:
    """Alle Personen und Familien in einem Aufruf – Grundlage für die Baumansicht."""
    return TreeOut(
        persons=[to_person_out(session, p) for p in list_persons(session)],
        families=[to_family_out(session, f) for f in list_families(session)],
    )
```

- [ ] **Step 4: Router einbinden** – Import `from stammbaum.api import families, persons, tree`, vor `return app`:

```python
    app.include_router(tree.router)
```

- [ ] **Step 5: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/api/tree.py backend/stammbaum/main.py backend/tests/test_api_tree.py
git commit -m "feat: Endpunkt für den Gesamtbaum"
```

---

## Chunk 5: Export, Sicherung, Testdaten

### Task 13: GEDCOM-5.5.1-Export

**Files:**
- Create: `backend/stammbaum/services/gedcom_export.py`, `backend/stammbaum/api/files.py`
- Modify: `backend/stammbaum/main.py`
- Test: `backend/tests/test_gedcom_export.py`

- [ ] **Step 1: Failing Tests** – `backend/tests/test_gedcom_export.py`

```python
from stammbaum.db.models import Family, FamilyChild, Person
from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate
from stammbaum.services.gedcom_export import export_gedcom


def person(pid, given, surname, sex="U", **fields):
    return Person(id=pid, given_names=given, surname=surname, sex=sex, **fields)


def block(lines, header):
    """Zeilen eines Datensatzes (ab Kopfzeile bis zum nächsten Level-0-Eintrag)."""
    start = lines.index(header)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("0 "))
    return lines[start + 1 : end]


def test_header_and_trailer():
    lines = export_gedcom([], []).splitlines()
    assert lines[0] == "0 HEAD"
    assert "2 VERS 5.5.1" in lines
    assert "1 CHAR UTF-8" in lines
    assert "0 @U1@ SUBM" in lines
    assert lines[-1] == "0 TRLR"


def test_person_record():
    maria = person(
        1,
        "Maria",
        "Berger",
        "F",
        birth_name="Huber",
        title="Dr.",
        birth_date=FuzzyDate(qualifier="about", date1=PartialDate(year=1890)),
        birth_place="Ried",
        occupation="Bäuerin",
    )
    lines = export_gedcom([maria], []).splitlines()
    assert block(lines, "0 @I1@ INDI") == [
        "1 NAME Maria /Berger/",
        "2 GIVN Maria",
        "2 SURN Berger",
        "2 NPFX Dr.",
        "1 NAME Maria /Huber/",
        "2 TYPE birth",
        "1 SEX F",
        "1 BIRT",
        "2 DATE ABT 1890",
        "2 PLAC Ried",
        "1 OCCU Bäuerin",
    ]


def test_diverse_is_exported_as_unknown():
    lines = export_gedcom([person(1, "Alex", "Berger", "X")], []).splitlines()
    assert "1 SEX U" in lines


def test_multiline_note_and_at_sign():
    p = person(1, "A", "B", notes="Mail: a@b.de\nzweite Zeile")
    lines = export_gedcom([p], []).splitlines()
    assert "1 NOTE Mail: a@@b.de" in lines
    assert "2 CONT zweite Zeile" in lines


def test_family_links_and_roles():
    mother = person(1, "Maria", "Berger", "F")
    father = person(2, "Johann", "Berger", "M")
    child = person(3, "Karl", "Berger", "M")
    family = Family(
        id=1,
        partner1_id=1,  # Frau als Partner 1 → muss trotzdem WIFE werden
        partner2_id=2,
        kind="marriage",
        marriage_date=FuzzyDate(date1=PartialDate(year=1914, month=2, day=10)),
        children=[FamilyChild(child_id=3, relation="adopted")],
    )
    lines = export_gedcom([mother, father, child], [family]).splitlines()

    assert block(lines, "0 @F1@ FAM") == [
        "1 HUSB @I2@",
        "1 WIFE @I1@",
        "1 CHIL @I3@",
        "1 MARR",
        "2 DATE 10 FEB 1914",
    ]
    assert "1 FAMS @F1@" in block(lines, "0 @I1@ INDI")
    child_lines = block(lines, "0 @I3@ INDI")
    famc = child_lines.index("1 FAMC @F1@")
    assert child_lines[famc + 1] == "2 PEDI adopted"


def test_partnership_has_no_marriage_event():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="partnership", children=[])
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == []


def test_marriage_without_details():
    family = Family(id=1, partner1_id=None, partner2_id=None, kind="marriage", children=[])
    assert block(export_gedcom([], [family]).splitlines(), "0 @F1@ FAM") == ["1 MARR Y"]


def test_export_endpoint(client, make_person):
    make_person("Johann", "Berger")
    response = client.get("/api/export/gedcom")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert response.text.startswith("0 HEAD")
    assert "1 NAME Johann /Berger/" in response.text
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_gedcom_export.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `backend/stammbaum/services/gedcom_export.py`**

```python
"""Export im Format GEDCOM 5.5.1.

Bewusst in Kauf genommene Grenzen von 5.5.1:
- Geschlecht "divers" (X) existiert nicht → wird als U (unbekannt) exportiert.
- Nicht-eheliche Partnerschaften haben kein eigenes Ereignis → kein MARR/DIV.
- Gleichgeschlechtliche Paare: HUSB/WIFE folgen der Reihenfolge Partner 1/2.
- Sehr lange Zeilen (> 255 Zeichen) werden noch nicht per CONC umbrochen.
"""

from collections import defaultdict

from stammbaum.db.models import Family, Person
from stammbaum.domain.fuzzy_date import FuzzyDate
from stammbaum.services.gedcom_dates import format_gedcom_date

SEX = {"M": "M", "F": "F", "X": "U", "U": "U"}
PEDIGREE = {"adopted": "adopted", "foster": "foster"}  # "birth" ist Standard, wird nicht geschrieben

HEADER = [
    "0 HEAD",
    "1 SOUR STAMMBAUM",
    "2 NAME Stammbaum",
    "1 SUBM @U1@",
    "1 GEDC",
    "2 VERS 5.5.1",
    "2 FORM LINEAGE-LINKED",
    "1 CHAR UTF-8",
]
FOOTER = ["0 @U1@ SUBM", "1 NAME Stammbaum", "0 TRLR"]


def _escape(text: str) -> str:
    """In GEDCOM-Werten muss '@' verdoppelt werden."""
    return text.replace("@", "@@")


def _person_ref(person_id: int) -> str:
    return f"@I{person_id}@"


def _family_ref(family_id: int) -> str:
    return f"@F{family_id}@"


def _event(lines: list[str], tag: str, date: FuzzyDate | None, place: str | None) -> None:
    if date is None and not place:
        return
    lines.append(f"1 {tag}")
    if date is not None:
        lines.append(f"2 DATE {format_gedcom_date(date)}")
    if place:
        lines.append(f"2 PLAC {_escape(place)}")


def _note(lines: list[str], text: str) -> None:
    first, *rest = text.replace("\r\n", "\n").split("\n")
    lines.append(f"1 NOTE {_escape(first)}".rstrip())
    for line in rest:
        lines.append(f"2 CONT {_escape(line)}".rstrip())


def _person(
    lines: list[str],
    person: Person,
    spouse_in: dict[int, list[int]],
    child_in: dict[int, list[tuple[int, str]]],
) -> None:
    given = _escape(person.given_names or "")
    surname = _escape(person.surname or "")
    lines.append(f"0 {_person_ref(person.id)} INDI")
    lines.append("1 NAME " + f"{given} /{surname}/".strip())
    if given:
        lines.append(f"2 GIVN {given}")
    if surname:
        lines.append(f"2 SURN {surname}")
    if person.title:
        lines.append(f"2 NPFX {_escape(person.title)}")
    if person.birth_name:
        lines.append("1 NAME " + f"{given} /{_escape(person.birth_name)}/".strip())
        lines.append("2 TYPE birth")
    lines.append(f"1 SEX {SEX.get(person.sex, 'U')}")
    _event(lines, "BIRT", person.birth_date, person.birth_place)
    _event(lines, "DEAT", person.death_date, person.death_place)
    if person.occupation:
        lines.append(f"1 OCCU {_escape(person.occupation)}")
    if person.notes:
        _note(lines, person.notes)
    for family_id in spouse_in.get(person.id, []):
        lines.append(f"1 FAMS {_family_ref(family_id)}")
    for family_id, relation in child_in.get(person.id, []):
        lines.append(f"1 FAMC {_family_ref(family_id)}")
        if relation in PEDIGREE:
            lines.append(f"2 PEDI {PEDIGREE[relation]}")


def _spouse_roles(family: Family, sex_of: dict[int, str]) -> tuple[int | None, int | None]:
    """GEDCOM 5.5.1 unterscheidet HUSB/WIFE – Zuordnung über das Geschlecht."""
    husband, wife = family.partner1_id, family.partner2_id
    if sex_of.get(husband) == "F" or sex_of.get(wife) == "M":
        husband, wife = wife, husband
    return husband, wife


def _family(lines: list[str], family: Family, sex_of: dict[int, str]) -> None:
    lines.append(f"0 {_family_ref(family.id)} FAM")
    husband, wife = _spouse_roles(family, sex_of)
    if husband is not None:
        lines.append(f"1 HUSB {_person_ref(husband)}")
    if wife is not None:
        lines.append(f"1 WIFE {_person_ref(wife)}")
    for link in family.children:
        lines.append(f"1 CHIL {_person_ref(link.child_id)}")
    if family.kind == "marriage":
        if family.marriage_date is None and not family.marriage_place:
            lines.append("1 MARR Y")  # Ehe ist bekannt, Details nicht
        else:
            _event(lines, "MARR", family.marriage_date, family.marriage_place)
        _event(lines, "DIV", family.end_date, None)


def export_gedcom(persons: list[Person], families: list[Family]) -> str:
    spouse_in: dict[int, list[int]] = defaultdict(list)
    child_in: dict[int, list[tuple[int, str]]] = defaultdict(list)
    for family in families:
        for partner_id in (family.partner1_id, family.partner2_id):
            if partner_id is not None:
                spouse_in[partner_id].append(family.id)
        for link in family.children:
            child_in[link.child_id].append((family.id, link.relation))
    sex_of = {p.id: p.sex for p in persons}

    lines = list(HEADER)
    for person in persons:
        _person(lines, person, spouse_in, child_in)
    for family in families:
        _family(lines, family, sex_of)
    lines += FOOTER
    return "\n".join(lines) + "\n"
```

- [ ] **Step 4: `backend/stammbaum/api/files.py`** (Datei-Ausgaben; Sicherung folgt in Task 14)

```python
from fastapi import APIRouter
from fastapi.responses import Response

from stammbaum.api.deps import SessionDep
from stammbaum.services.families import list_families
from stammbaum.services.gedcom_export import export_gedcom
from stammbaum.services.persons import list_persons

router = APIRouter(prefix="/api", tags=["Dateien"])


@router.get("/export/gedcom")
def export_gedcom_file(session: SessionDep) -> Response:
    content = export_gedcom(list_persons(session), list_families(session))
    return Response(
        content=content,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="stammbaum.ged"'},
    )
```

- [ ] **Step 5: Router einbinden** – Import `from stammbaum.api import families, files, persons, tree`, vor `return app`:

```python
    app.include_router(files.router)
```

- [ ] **Step 6: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 7: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/services/gedcom_export.py backend/stammbaum/api/files.py backend/stammbaum/main.py backend/tests/test_gedcom_export.py
git commit -m "feat: GEDCOM-5.5.1-Export"
```

---

### Task 14: Datensicherung

**Files:**
- Create: `backend/stammbaum/services/backup.py`
- Modify: `backend/stammbaum/api/files.py`
- Test: `backend/tests/test_backup.py`

- [ ] **Step 1: Failing Tests** – `backend/tests/test_backup.py`

```python
import sqlite3
from datetime import datetime

from stammbaum.db.session import make_engine
from stammbaum.services.backup import create_backup


def count_persons(path):
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT COUNT(*) FROM person").fetchone()[0]
    finally:
        connection.close()


def test_create_backup_copies_data(client, make_person, settings):
    make_person()
    engine = make_engine(settings.db_url)
    target = create_backup(engine, settings.backup_dir, now=datetime(2026, 11, 9, 14, 30, 5))
    engine.dispose()
    assert target.name == "stammbaum-20261109-143005.db"
    assert count_persons(target) == 1


def test_backup_endpoint_returns_file(client, make_person, settings):
    make_person()
    response = client.post("/api/backup")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    backups = list(settings.backup_dir.glob("stammbaum-*.db"))
    assert len(backups) == 1
    assert count_persons(backups[0]) == 1
```

- [ ] **Step 2: Tests laufen lassen**

Run: `uv run pytest tests/test_backup.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: `backend/stammbaum/services/backup.py`**

```python
"""Sicherung der SQLite-Datenbank.

Nutzt die Backup-API von SQLite statt einer Dateikopie: Die ist auch dann konsistent,
wenn gerade eine Verbindung offen ist oder geschrieben wird.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import Engine


def create_backup(engine: Engine, backup_dir: Path, now: datetime | None = None) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = backup_dir / f"stammbaum-{stamp}.db"

    source = engine.raw_connection()
    try:
        destination = sqlite3.connect(target)
        try:
            source.driver_connection.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()
    return target
```

- [ ] **Step 4: Endpunkt in `backend/stammbaum/api/files.py` ergänzen**

Imports ergänzen:

```python
from fastapi import Request
from fastapi.responses import FileResponse

from stammbaum.services.backup import create_backup
```

Am Dateiende:

```python
@router.post("/backup")
def backup_database(request: Request) -> FileResponse:
    """Legt eine Sicherung in data/backups an und liefert sie zum Herunterladen aus."""
    target = create_backup(request.app.state.engine, request.app.state.settings.backup_dir)
    return FileResponse(target, filename=target.name, media_type="application/vnd.sqlite3")
```

- [ ] **Step 5: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add backend/stammbaum/services/backup.py backend/stammbaum/api/files.py backend/tests/test_backup.py
git commit -m "feat: Datensicherung per Knopfdruck"
```

---

### Task 15: Testdaten und Seed-Skript

**Files:**
- Create: `seed/testfamilie.json`, `backend/stammbaum/seed.py`
- Test: `backend/tests/test_seed.py`

Stammbaum der fiktiven Familie (G = Generation):

```
G1  Johann Berger ⚭ Maria geb. Huber           Friedrich Lindner ⚭ Anna geb. Wolf
G2  Karl ⚭ (1) Hedwig geb. Lindner  ⚭ (2) Rosa geb. Krämer     Ernst Dr. ⚭ Helga geb. Frank
    Elisabeth Berger ⚯ Georg Sommer (Partnerschaft, getrennt 1962)
G3  Thomas Dipl.-Ing. ⚭ Sabine geb. Keller, Ursula   (aus Ehe 1)
    Peter (aus Ehe 2 → Halbbruder)   Monika Sommer   Klaus Lindner
G4  Julia Dr. med., Markus (adoptiert)   Lena (Mutter unbekannt)
```

- [ ] **Step 1: `seed/testfamilie.json` anlegen**

```json
{
  "persons": [
    {"key": "p01", "given_names": "Johann", "surname": "Berger", "sex": "M",
     "birth_date": {"qualifier": "about", "date1": {"year": 1890}}, "birth_place": "Hollenbach",
     "death_date": {"date1": {"year": 1956, "month": 11, "day": 3}}, "death_place": "Hollenbach",
     "occupation": "Landwirt"},
    {"key": "p02", "given_names": "Maria", "surname": "Berger", "birth_name": "Huber", "sex": "F",
     "birth_date": {"date1": {"year": 1893, "month": 3, "day": 12}}, "birth_place": "Ried",
     "death_date": {"date1": {"year": 1971}}, "occupation": "Bäuerin"},
    {"key": "p03", "given_names": "Friedrich", "surname": "Lindner", "sex": "M",
     "birth_date": {"date1": {"year": 1888}}, "birth_place": "Steinach",
     "death_date": {"qualifier": "before", "date1": {"year": 1945}}, "occupation": "Schmied",
     "notes": "Gilt seit dem Krieg als verschollen."},
    {"key": "p04", "given_names": "Anna", "surname": "Lindner", "birth_name": "Wolf", "sex": "F",
     "birth_date": {"date1": {"year": 1895, "month": 7}}, "birth_place": "Steinach",
     "death_date": {"date1": {"year": 1960, "month": 2, "day": 14}}, "occupation": "Näherin"},
    {"key": "p05", "given_names": "Karl", "surname": "Berger", "sex": "M",
     "birth_date": {"date1": {"year": 1919, "month": 5, "day": 2}}, "birth_place": "Hollenbach",
     "death_date": {"date1": {"year": 1988, "month": 9, "day": 30}}, "death_place": "Augsburg",
     "occupation": "Tischlermeister"},
    {"key": "p06", "given_names": "Elisabeth", "surname": "Berger", "sex": "F",
     "birth_date": {"date1": {"year": 1921, "month": 1, "day": 15}}, "birth_place": "Hollenbach",
     "death_date": {"date1": {"year": 2003}}, "occupation": "Verkäuferin"},
    {"key": "p07", "given_names": "Hedwig", "surname": "Berger", "birth_name": "Lindner", "sex": "F",
     "birth_date": {"date1": {"year": 1922, "month": 4, "day": 9}}, "birth_place": "Steinach",
     "death_date": {"date1": {"year": 1950, "month": 12, "day": 1}}, "death_place": "Augsburg"},
    {"key": "p08", "given_names": "Rosa", "surname": "Berger", "birth_name": "Krämer", "sex": "F",
     "birth_date": {"qualifier": "after", "date1": {"year": 1924}},
     "death_date": {"date1": {"year": 2010, "month": 6, "day": 18}}, "death_place": "Augsburg",
     "occupation": "Schneiderin", "notes": "Eltern unbekannt."},
    {"key": "p09", "given_names": "Ernst", "surname": "Lindner", "title": "Dr.", "sex": "M",
     "birth_date": {"date1": {"year": 1924, "month": 10, "day": 21}}, "birth_place": "Steinach",
     "death_date": {"date1": {"year": 1999, "month": 3, "day": 5}}, "death_place": "München",
     "occupation": "Studienrat"},
    {"key": "p10", "given_names": "Helga", "surname": "Lindner", "birth_name": "Frank", "sex": "F",
     "birth_date": {"date1": {"year": 1928, "month": 2, "day": 29}}, "birth_place": "Regensburg",
     "death_date": {"date1": {"year": 2011}}, "occupation": "Apothekerin"},
    {"key": "p11", "given_names": "Georg", "surname": "Sommer", "sex": "M",
     "birth_date": {"qualifier": "between", "date1": {"year": 1918}, "date2": {"year": 1921}},
     "death_date": {"date1": {"year": 1979, "month": 8, "day": 12}}, "occupation": "Kraftfahrer"},
    {"key": "p12", "given_names": "Thomas", "surname": "Berger", "title": "Dipl.-Ing.", "sex": "M",
     "birth_date": {"date1": {"year": 1947, "month": 8, "day": 14}}, "birth_place": "Augsburg",
     "occupation": "Ingenieur"},
    {"key": "p13", "given_names": "Sabine", "surname": "Berger", "birth_name": "Keller", "sex": "F",
     "birth_date": {"date1": {"year": 1950, "month": 11, "day": 23}}, "birth_place": "Friedberg",
     "occupation": "Lehrerin"},
    {"key": "p14", "given_names": "Ursula", "surname": "Berger", "sex": "F",
     "birth_date": {"date1": {"year": 1949, "month": 3, "day": 3}}, "birth_place": "Augsburg",
     "occupation": "Krankenschwester"},
    {"key": "p15", "given_names": "Peter", "surname": "Berger", "sex": "M",
     "birth_date": {"date1": {"year": 1953, "month": 6, "day": 10}}, "birth_place": "Augsburg",
     "death_date": {"date1": {"year": 2015, "month": 1, "day": 20}}, "occupation": "Elektriker"},
    {"key": "p16", "given_names": "Monika", "surname": "Sommer", "sex": "F",
     "birth_date": {"date1": {"year": 1955, "month": 9, "day": 1}}, "birth_place": "Augsburg",
     "occupation": "Buchhalterin"},
    {"key": "p17", "given_names": "Klaus", "surname": "Lindner", "sex": "M",
     "birth_date": {"date1": {"year": 1956, "month": 12, "day": 24}}, "birth_place": "München",
     "occupation": "Architekt"},
    {"key": "p18", "given_names": "Julia", "surname": "Berger", "title": "Dr. med.", "sex": "F",
     "birth_date": {"date1": {"year": 1978, "month": 4, "day": 17}}, "birth_place": "Augsburg",
     "occupation": "Ärztin"},
    {"key": "p19", "given_names": "Markus", "surname": "Berger", "sex": "M",
     "birth_date": {"date1": {"year": 1981, "month": 7, "day": 7}}, "birth_place": "Augsburg",
     "occupation": "Informatiker", "notes": "Im Alter von zwei Jahren adoptiert."},
    {"key": "p20", "given_names": "Lena", "surname": "Berger", "sex": "F",
     "birth_date": {"date1": {"year": 1985, "month": 5, "day": 30}},
     "occupation": "Grafikdesignerin", "notes": "Mutter unbekannt."}
  ],
  "families": [
    {"partner1": "p01", "partner2": "p02", "kind": "marriage",
     "marriage_date": {"date1": {"year": 1914, "month": 2, "day": 10}}, "marriage_place": "Hollenbach",
     "children": [{"person": "p05"}, {"person": "p06"}]},
    {"partner1": "p03", "partner2": "p04", "kind": "marriage",
     "marriage_date": {"qualifier": "about", "date1": {"year": 1920}}, "marriage_place": "Steinach",
     "children": [{"person": "p07"}, {"person": "p09"}]},
    {"partner1": "p05", "partner2": "p07", "kind": "marriage",
     "marriage_date": {"date1": {"year": 1946, "month": 5, "day": 18}}, "marriage_place": "Augsburg",
     "children": [{"person": "p12"}, {"person": "p14"}]},
    {"partner1": "p05", "partner2": "p08", "kind": "marriage",
     "marriage_date": {"date1": {"year": 1952, "month": 4, "day": 26}}, "marriage_place": "Augsburg",
     "children": [{"person": "p15"}]},
    {"partner1": "p06", "partner2": "p11", "kind": "partnership",
     "end_date": {"date1": {"year": 1962}},
     "children": [{"person": "p16"}]},
    {"partner1": "p09", "partner2": "p10", "kind": "marriage",
     "marriage_date": {"date1": {"year": 1954}}, "marriage_place": "München",
     "children": [{"person": "p17"}]},
    {"partner1": "p12", "partner2": "p13", "kind": "marriage",
     "marriage_date": {"date1": {"year": 1976, "month": 6, "day": 12}}, "marriage_place": "Friedberg",
     "children": [{"person": "p18"}, {"person": "p19", "relation": "adopted"}]},
    {"partner1": "p15", "kind": "unknown",
     "children": [{"person": "p20"}]}
  ]
}
```

- [ ] **Step 2: Failing Tests** – `backend/tests/test_seed.py`

```python
import json
from functools import cache

from stammbaum.config import PROJECT_ROOT
from stammbaum.domain.fuzzy_date import Qualifier
from stammbaum.seed import load_seed, main
from stammbaum.services.families import list_families, parents_lookup
from stammbaum.services.persons import list_persons
from stammbaum.services.warnings import family_warnings, person_warnings

SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"


def load_test_family(session):
    return load_seed(session, json.loads(SEED_FILE.read_text(encoding="utf-8")))


def test_counts(session):
    load_test_family(session)
    assert len(list_persons(session)) == 20
    assert len(list_families(session)) == 8


def test_four_generations(session):
    load_test_family(session)
    parents_of = parents_lookup(session)

    @cache
    def generation(person_id):
        return 1 + max((generation(p) for p in parents_of(person_id)), default=0)

    assert max(generation(p.id) for p in list_persons(session)) == 4


def test_test_data_is_plausible(session):
    load_test_family(session)
    for person in list_persons(session):
        assert person_warnings(session, person) == [], person.given_names
    for family in list_families(session):
        assert family_warnings(session, family) == []


def test_edge_cases_are_present(session):
    ids = load_test_family(session)
    families = list_families(session)
    persons = list_persons(session)

    karl = ids["p05"]
    assert sum(karl in (f.partner1_id, f.partner2_id) for f in families) == 2  # Zweitehe
    assert any(f.kind == "partnership" for f in families)
    assert any(f.partner2_id is None for f in families)  # unbekannter Elternteil
    assert any(link.relation == "adopted" for f in families for link in f.children)
    qualifiers = {
        date.qualifier
        for p in persons
        for date in (p.birth_date, p.death_date)
        if date is not None
    }
    assert {Qualifier.ABOUT, Qualifier.BEFORE, Qualifier.AFTER, Qualifier.BETWEEN} <= qualifiers


def test_main_refuses_to_overwrite_and_backs_up_on_reset(tmp_path, monkeypatch):
    monkeypatch.setenv("STAMMBAUM_DATA_DIR", str(tmp_path))
    assert main([]) == 0
    assert main([]) == 1  # Datenbank nicht leer → Abbruch ohne --reset
    assert main(["--reset"]) == 0
    assert len(list((tmp_path / "backups").glob("stammbaum-*.db"))) == 1
```

- [ ] **Step 3: Tests laufen lassen**

Run: `uv run pytest tests/test_seed.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'stammbaum.seed'`)

- [ ] **Step 4: `backend/stammbaum/seed.py`**

```python
"""Testdaten laden.

    uv run python -m stammbaum.seed            # nur in leere Datenbank
    uv run python -m stammbaum.seed --reset    # Datenbank sichern, löschen, neu befüllen
"""

import argparse
import json
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from stammbaum.config import PROJECT_ROOT, load_settings
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.models import Person
from stammbaum.db.session import make_engine
from stammbaum.schemas import FamilyIn, PersonIn
from stammbaum.services.backup import create_backup
from stammbaum.services.families import create_family
from stammbaum.services.persons import create_person

DEFAULT_SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"


def load_seed(session: Session, data: dict[str, Any]) -> dict[str, int]:
    """Legt Personen und Familien an. Familien verweisen über "key" auf Personen.

    Gibt die Zuordnung key → Datenbank-ID zurück.
    """
    ids: dict[str, int] = {}
    for entry in data["persons"]:
        fields = {name: value for name, value in entry.items() if name != "key"}
        ids[entry["key"]] = create_person(session, PersonIn.model_validate(fields)).id

    for entry in data["families"]:
        family = FamilyIn.model_validate(
            {
                "partner1_id": ids[entry["partner1"]] if "partner1" in entry else None,
                "partner2_id": ids[entry["partner2"]] if "partner2" in entry else None,
                "kind": entry.get("kind", "unknown"),
                "marriage_date": entry.get("marriage_date"),
                "marriage_place": entry.get("marriage_place"),
                "end_date": entry.get("end_date"),
                "children": [
                    {"child_id": ids[c["person"]], "relation": c.get("relation", "birth")}
                    for c in entry.get("children", [])
                ],
            }
        )
        create_family(session, family)
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Testdaten in die Datenbank laden.")
    parser.add_argument("--file", type=Path, default=DEFAULT_SEED_FILE)
    parser.add_argument(
        "--reset", action="store_true", help="Datenbank vorher sichern und neu anlegen"
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    if args.reset and settings.db_path.exists():
        # Sicherheitsnetz: Vor dem Löschen immer eine Sicherung anlegen.
        engine = make_engine(settings.db_url)
        backup = create_backup(engine, settings.backup_dir)
        engine.dispose()
        settings.db_path.unlink()
        print(f"Sicherung angelegt: {backup}")

    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    try:
        with Session(engine) as session:
            if session.scalar(select(func.count()).select_from(Person)):
                print("Die Datenbank ist nicht leer. Mit --reset sichern und neu anlegen.")
                return 1
            data = json.loads(args.file.read_text(encoding="utf-8"))
            ids = load_seed(session, data)
    finally:
        engine.dispose()

    print(f"{len(ids)} Personen geladen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Tests laufen lassen**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 6: Commit (nach Freigabe)**

```bash
git add seed/testfamilie.json backend/stammbaum/seed.py backend/tests/test_seed.py
git commit -m "feat: Testfamilie mit 20 Personen und Seed-Skript"
```

---

### Task 16: Gesamtprüfung und Roadmap

**Files:**
- Modify: `ROADMAP.md`

- [ ] **Step 1: Linter**

Run: `uv run ruff check . && uv run ruff format --check .`
Expected: keine Befunde. Falls doch: `uv run ruff check --fix .` und `uv run ruff format .`,
dann Tests erneut.

- [ ] **Step 2: Vollständiger Testlauf**

Run: `uv run pytest -v`
Expected: alle PASS

- [ ] **Step 3: Manueller Test im Browser**

Run: `uv run python -m stammbaum.seed --reset` → `20 Personen geladen.`
Run: `uv run python -m stammbaum` → Server läuft auf `http://127.0.0.1:8000`
Prüfen unter `http://127.0.0.1:8000/docs` (automatische API-Doku von FastAPI):
- `GET /api/tree` liefert 20 Personen, 8 Familien, keine Warnungen
- `GET /api/export/gedcom` liefert eine `.ged`-Datei; optional zur Kontrolle in Gramps oder
  Ahnenblatt importieren
- `POST /api/backup` legt eine Datei in `data/backups/` an

- [ ] **Step 4: `ROADMAP.md` aktualisieren**

In Phase 0 abhaken: Projektstruktur (Backend), Lizenz/README/.gitignore, Python-Setup,
Testdaten, Seed-Skript. In Phase 1 abhaken: unscharfes Datum, Datenmodell, beide API-Punkte,
Validierung, `GET /api/tree`, GEDCOM-Export, Datensicherung.

- [ ] **Step 5: Commit (nach Freigabe)**

```bash
git add ROADMAP.md
git commit -m "docs: Roadmap nach Abschluss von Plan 1 aktualisiert"
```

---

## Ausblick: Plan 2 (wird nach Abschluss dieses Plans geschrieben)

Frontend-Setup (Node/npm installieren, Vite + Svelte + TypeScript, Vitest), FastAPI liefert das
gebaute Frontend aus, Layout-Spike (`family-chart` vs. ELK.js vs. eigenes Layout) anhand der
Testfamilie, klassische Baumansicht mit Zoom/Pan, Personenformular mit Schnellaktionen,
Buttons für GEDCOM-Export und Sicherung (über die Datei-Abstraktionsschicht).

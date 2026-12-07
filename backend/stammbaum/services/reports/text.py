"""Deutsche Texte für die Berichte (Plan 22): Daten, Orte, Lebenszeilen, Namen, Überschriften.

Reine Funktionen ohne Datenbank – damit gut einzeln testbar.
"""

from __future__ import annotations

from stammbaum.domain.fuzzy_date import FuzzyDate, PartialDate, Qualifier

MONTHS = (
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
)

UNNAMED = "Unbenannt"  # wie im Frontend (labels.de.ts → unnamed)
LIVING = "Lebende Person"  # Platzhalter beim Anonymisieren (Plan 22, Entscheidung 2)
UNKNOWN_PARTNER = "Partner unbekannt"
# Ehezeichen; Noto Sans hat kein „⚭“ – pdf.py zeichnet an seiner Stelle zwei Ringe (Nutzerwahl).
MARRIAGE = "⚭"
# Art der Verbindung (Family.kind): Zeichen bzw. Wort vor Datum/Ort, Wort ohne Datum/Ort
UNION_SYMBOL = {"marriage": MARRIAGE, "partnership": "Partnerschaft", "unknown": "Verbindung"}
UNION_WORD = {"marriage": "verheiratet", "partnership": "Partnerschaft", "unknown": None}
UNION_END = {"marriage": "geschieden", "partnership": "getrennt", "unknown": "getrennt"}
RELATION_SUFFIX = {"adopted": "adoptiert", "foster": "Pflegekind"}
PARENTS_OF_KIND = {"adopted": "Adoptiveltern", "foster": "Pflegeeltern"}
FILENAME_MAX = 80
DEFAULT_FILENAME = "Bericht"

_PREFIX = {
    Qualifier.ABOUT: "um ",
    Qualifier.BEFORE: "vor ",
    Qualifier.AFTER: "nach ",
}


def partial(date: PartialDate) -> str:
    """„12. März 1890“, „März 1890“ oder „1890“."""
    if date.month is None:
        return str(date.year)
    month = MONTHS[date.month - 1]
    if date.day is None:
        return f"{month} {date.year}"
    return f"{date.day}. {month} {date.year}"


def fuzzy(date: FuzzyDate) -> str:
    """Unscharfes Datum ausgeschrieben, z. B. „um 1890“ oder „zwischen 1880 und 1885“."""
    first = partial(date.date1)
    if date.qualifier is Qualifier.BETWEEN and date.date2 is not None:
        return f"zwischen {first} und {partial(date.date2)}"
    return _PREFIX.get(date.qualifier, "") + first


def place_text(name: str | None, parish: str | None = None) -> str | None:
    """Ortsname, mit Kirchengemeinde in Klammern; ohne Namen kein Ort."""
    name = (name or "").strip()
    if not name:
        return None
    parish = (parish or "").strip()
    return f"{name} (Kirchengemeinde {parish})" if parish else name


def event(symbol: str, date: FuzzyDate | None, place: str | None) -> str | None:
    """„* 12. März 1890 in Novi Sad“; ohne Datum und Ort None."""
    parts = [symbol]
    if date is not None:
        parts.append(fuzzy(date))
    if place:
        parts.append(f"in {place}")
    return " ".join(parts) if len(parts) > 1 else None


def life_line(
    birth: FuzzyDate | None,
    birth_place: str | None,
    death: FuzzyDate | None,
    death_place: str | None,
) -> str:
    """Geburt und Tod in einer Zeile, leere Teile entfallen."""
    parts = [event("*", birth, birth_place), event("†", death, death_place)]
    return ", ".join(p for p in parts if p)


def display_name(title: str | None, given_names: str, surname: str, birth_name: str | None) -> str:
    """„Dr. Karl Berger (geb. Lindner)“; ganz ohne Namen „Unbenannt“."""
    words = [w.strip() for w in (title or "", given_names, surname) if w and w.strip()]
    name = " ".join(words) or UNNAMED
    born = (birth_name or "").strip()
    if born and born != surname.strip():
        name += f" (geb. {born})"
    return name


def _generation(n: int, names: tuple[str, ...]) -> str:
    head = f"{n}. Generation"
    return f"{head} – {names[n - 1]}" if 1 <= n <= len(names) else head


_ANCESTORS = (
    "Proband",
    "Eltern",
    "Großeltern",
    "Urgroßeltern",
    "Ururgroßeltern",
    "Urururgroßeltern",
)
_DESCENDANTS = ("Proband", "Kinder", "Enkel", "Urenkel", "Ururenkel", "Urururenkel")


def ancestor_generation(n: int) -> str:
    return _generation(n, _ANCESTORS)


def descendant_generation(n: int) -> str:
    return _generation(n, _DESCENDANTS)


def safe_filename(name: str) -> str:
    """Dateiname für den Speichern-Dialog: nur Buchstaben, Ziffern, Leerzeichen, - und _.

    Bewusst ohne Regex: eine Schleife bleibt auch bei riesigen Eingaben linear.
    """
    kept = "".join(c if c.isalnum() or c in "-_ " else " " for c in name)
    cleaned = " ".join(kept.split())[:FILENAME_MAX].strip()
    return f"{cleaned or DEFAULT_FILENAME}.pdf"

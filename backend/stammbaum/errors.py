"""Fachliche Fehler – werden in main.py auf HTTP-Statuscodes abgebildet."""


class NotFoundError(Exception):
    def __init__(self, entity: str, entity_id: int | str) -> None:
        super().__init__(f"{entity} {entity_id} wurde nicht gefunden.")


class DomainError(Exception):
    """Fachlich unmögliche Eingabe, z. B. ein Zyklus im Stammbaum."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

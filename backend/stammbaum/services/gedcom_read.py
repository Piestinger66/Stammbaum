"""GEDCOM lesen, Schicht 1 (Plan 12, Schritt 2): Datei → Datensätze.

Kennt nur die Form einer GEDCOM-Datei – Zeilen „Ebene [@Verweis@] TAG [Wert]“, die zu einem Baum
von Knoten werden –, nicht ihre Bedeutung. Personen und Familien macht daraus gedcom_import.py.

Großzügig beim Lesen (Dateien aus vielen Programmen): Leerzeilen, Einrückung, alle Zeilenenden,
Kleinbuchstaben-Tags, Zeilen über 255 Zeichen, Ebenensprünge. Zeilen ohne GEDCOM-Aufbau werden an
den Wert davor angehängt; alles Auffällige steht in `problems`, statt abzubrechen.

Zeichensätze: BOM, sonst Angabe in HEAD.CHAR – UTF-8, UNICODE (UTF-16), ANSI/Windows-1252,
ASCII, ANSEL (eigene Tabelle unten), IBMPC, MACINTOSH. Fehlt die Angabe oder stimmt sie nicht,
erst UTF-8, dann Windows-1252.
"""

import re
import unicodedata
from dataclasses import dataclass, field

# --- Knoten ----------------------------------------------------------------------------------


@dataclass
class Node:
    level: int
    tag: str
    value: str = ""
    xref: str | None = None
    line: int = 0
    children: list["Node"] = field(default_factory=list)

    def first(self, tag: str) -> "Node | None":
        return next((child for child in self.children if child.tag == tag), None)

    def all(self, tag: str) -> list["Node"]:
        return [child for child in self.children if child.tag == tag]

    def value_of(self, tag: str) -> str | None:
        child = self.first(tag)
        return None if child is None else child.value


@dataclass
class GedcomFile:
    records: list[Node]
    encoding: str
    problems: list[str]
    by_xref: dict[str, Node]
    version: str | None = None  # aus HEAD.GEDC.VERS, z. B. "5.5.1" oder "7.0"

    @property
    def is_v7(self) -> bool:
        return (self.version or "").startswith("7")

    def records_of(self, tag: str) -> list[Node]:
        return [record for record in self.records if record.tag == tag]


# --- Zeichensätze ----------------------------------------------------------------------------

# ANSEL (ANSI Z39.47 mit GEDCOM-Erweiterungen): 0xA1–0xCF Sonderzeichen, 0xE0–0xFE diakritische
# Zeichen, die VOR dem Grundbuchstaben stehen (Unicode: dahinter).
_ANSEL_SPACING = {
    0xA1: "Ł", 0xA2: "Ø", 0xA3: "Đ", 0xA4: "Þ", 0xA5: "Æ", 0xA6: "Œ", 0xA7: "ʹ",
    0xA8: "·", 0xA9: "♭", 0xAA: "®", 0xAB: "±", 0xAC: "Ơ", 0xAD: "Ư", 0xAE: "ʼ",
    0xB0: "ʻ", 0xB1: "ł", 0xB2: "ø", 0xB3: "đ", 0xB4: "þ", 0xB5: "æ", 0xB6: "œ",
    0xB7: "ʺ", 0xB8: "ı", 0xB9: "£", 0xBA: "ð", 0xBC: "ơ", 0xBD: "ư", 0xBE: "□",
    0xBF: "■", 0xC0: "°", 0xC1: "ℓ", 0xC2: "℗", 0xC3: "©", 0xC4: "♯", 0xC5: "¿",
    0xC6: "¡", 0xC7: "ß", 0xC8: "€", 0xCD: "e", 0xCE: "o", 0xCF: "ß",
}  # fmt: skip
_ANSEL_COMBINING = {
    0xE0: "̉", 0xE1: "̀", 0xE2: "́", 0xE3: "̂", 0xE4: "̃",
    0xE5: "̄", 0xE6: "̆", 0xE7: "̇", 0xE8: "̈", 0xE9: "̌",
    0xEA: "̊", 0xEB: "︠", 0xEC: "︡", 0xED: "̕", 0xEE: "̋",
    0xEF: "̐", 0xF0: "̧", 0xF1: "̨", 0xF2: "̣", 0xF3: "̤",
    0xF4: "̥", 0xF5: "̳", 0xF6: "̲", 0xF7: "̦", 0xF8: "̜",
    0xF9: "̮", 0xFA: "︢", 0xFB: "︣", 0xFE: "̓",
}  # fmt: skip


def decode_ansel(data: bytes) -> str:
    out: list[str] = []
    pending: list[str] = []  # diakritische Zeichen, die auf ihren Buchstaben warten
    for byte in data:
        if byte in _ANSEL_COMBINING:
            pending.append(_ANSEL_COMBINING[byte])
            continue
        if byte < 0x80:
            char = chr(byte)
        else:
            char = _ANSEL_SPACING.get(byte, "�")
        out.append(char)
        out.extend(pending)
        pending.clear()
    out.extend(pending)
    return unicodedata.normalize("NFC", "".join(out))


_CHARSETS = {
    "UTF-8": "UTF-8",
    "UTF8": "UTF-8",
    "UNICODE": "UTF-16",
    "UTF-16": "UTF-16",
    "ANSEL": "ANSEL",
    "ANSI": "Windows-1252",
    "WINDOWS": "Windows-1252",
    "IBM WINDOWS": "Windows-1252",
    "CP1252": "Windows-1252",
    "WINDOWS-1252": "Windows-1252",
    "LATIN1": "Windows-1252",
    "ISO-8859-1": "Windows-1252",
    "ASCII": "UTF-8",  # ASCII ist Teilmenge; manche Programme schreiben trotzdem Umlaute
    "IBMPC": "IBM850",
    "IBM DOS": "IBM850",
    "MACINTOSH": "Mac Roman",
}
_PYTHON_CODEC = {
    "UTF-8": "utf-8",
    "Windows-1252": "cp1252",
    "IBM850": "cp850",
    "Mac Roman": "mac_roman",
}
# Zeilenanfang auch nach einem einzelnen CR (alte Mac-Dateien) – ^ mit MULTILINE kennt nur \n.
_CHAR_LINE = re.compile(rb"(?:^|[\r\n])[ \t]*1[ \t]+CHAR[ \t]+([^\r\n]+)", re.IGNORECASE)


def decode(data: bytes) -> tuple[str, str, list[str]]:
    """Bytes → Text. Liefert (Text, Name des Zeichensatzes, Hinweise)."""
    problems: list[str] = []
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "UTF-8", problems
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace"), "UTF-16", problems
    # UTF-16 ohne BOM: jedes zweite Byte am Anfang ist 0
    if data[:2] == b"0\x00":
        return data.decode("utf-16-le", errors="replace"), "UTF-16", problems
    if data[:2] == b"\x000":
        return data.decode("utf-16-be", errors="replace"), "UTF-16", problems

    match = _CHAR_LINE.search(data[:4096])
    declared = match.group(1).decode("ascii", errors="replace").strip().upper() if match else None
    charset = _CHARSETS.get(declared or "", None)
    if declared and charset is None:
        problems.append(f"Unbekannter Zeichensatz „{declared}“ – gelesen als UTF-8/Windows-1252.")

    if charset == "ANSEL":
        return decode_ansel(data), "ANSEL", problems
    if charset in (None, "UTF-8"):
        try:
            return data.decode("utf-8"), "UTF-8", problems
        except UnicodeDecodeError:
            if charset == "UTF-8":
                problems.append(
                    "Zeichensatz laut Datei UTF-8, tatsächlich aber nicht – gelesen als "
                    "Windows-1252 (Umlaute bitte prüfen)."
                )
            return data.decode("cp1252", errors="replace"), "Windows-1252", problems
    return data.decode(_PYTHON_CODEC[charset], errors="replace"), charset, problems


# --- Zeilen → Baum ---------------------------------------------------------------------------

_LINE = re.compile(r"^\s*(\d{1,2})\s+(?:(@[^@\s]+@)\s+)?([A-Za-z0-9_]+)(?: (.*))?$")
_POINTER = re.compile(r"^@[^@\s]+@$")


def _header_version(lines: list[str]) -> str | None:
    """VERS unter HEAD.GEDC – vorab gebraucht, weil 7.0 eine andere @@-Regel hat."""
    in_gedc = False
    for raw in lines[1:]:
        match = _LINE.match(raw)
        if match is None:
            continue
        level, tag = int(match.group(1)), match.group(3).upper()
        if level == 0:
            break
        if level == 1:
            in_gedc = tag == "GEDC"
        elif in_gedc and level == 2 and tag == "VERS":
            return (match.group(4) or "").strip() or None
    return None


def _unescape(value: str, v7: bool) -> str:
    """@@ steht für @. 5.5.1: überall; 7.0: nur am Anfang des Werts (sonst bleibt @@ stehen)."""
    if _POINTER.match(value):
        return value
    if v7:
        return value[1:] if value.startswith("@@") else value
    return value.replace("@@", "@")


def read_gedcom(data: bytes) -> GedcomFile:
    """Liest eine GEDCOM-Datei. ValueError, wenn es gar keine ist."""
    text, encoding, problems = decode(data)
    text = text.lstrip("﻿")
    if not re.match(r"^\s*0\s+HEAD\b", text, re.IGNORECASE):
        raise ValueError("Das ist keine GEDCOM-Datei (sie muss mit „0 HEAD“ beginnen).")

    lines = re.split(r"\r\n|\r|\n", text)
    version = _header_version(lines)
    v7 = (version or "").startswith("7")
    records: list[Node] = []
    stack: list[Node] = []
    loose: list[int] = []  # Zeilen ohne GEDCOM-Aufbau, die an die Angabe davor angehängt wurden
    # Fortsetzungen je Knoten erst sammeln und nach dem Lesen einmal zusammenfügen: „node.value +=“
    # kopiert bei jedem Anhängen den ganzen bisherigen Wert – bei Millionen Folgezeilen einer
    # präparierten Datei quadratisch viel Arbeit. Schlüssel ist id(node) (Node ist nicht hashbar).
    pieces: dict[int, tuple[Node, list[str]]] = {}

    def append(node: Node, piece: str) -> None:
        pieces.setdefault(id(node), (node, [node.value]))[1].append(piece)

    for number, raw in enumerate(lines, start=1):
        if not raw.strip():
            continue
        match = _LINE.match(raw)
        if match is None:
            # Manche Programme (MyHeritage) brechen lange Texte ohne CONT um – solche Zeilen
            # gehören zum Wert davor. Nichts verwerfen.
            if stack:
                append(stack[-1], "\n" + raw.rstrip())
                loose.append(number)
            else:
                problems.append(f"Zeile {number} ist unlesbar und wurde übersprungen: „{raw[:60]}“")
            continue
        level = int(match.group(1))
        tag = match.group(3).upper()
        value = _unescape(match.group(4) or "", v7)

        if tag in ("CONC", "CONT") and stack and level >= 1:
            # Fortsetzung gehört zum Knoten eine Ebene darüber
            owner = stack[min(level - 1, len(stack) - 1)]
            append(owner, ("\n" if tag == "CONT" else "") + value)
            continue

        node = Node(level=level, tag=tag, value=value, xref=match.group(2), line=number)
        if level == 0:
            if records and records[-1].tag == "TRLR":
                break
            records.append(node)
            stack = [node]
            continue
        if not stack:
            problems.append(f"Zeile {number}: Eintrag ohne Datensatz – übersprungen.")
            continue
        if level > len(stack):
            problems.append(f"Zeile {number}: Ebene springt von {len(stack) - 1} auf {level}.")
            level = len(stack)
        del stack[level:]
        stack[-1].children.append(node)
        stack.append(node)

    for node, parts in pieces.values():
        node.value = "".join(parts)
    if loose:
        problems.append(
            f"{len(loose)} Zeilen ohne GEDCOM-Aufbau wurden an die Angabe davor angehängt "
            f"(erste: Zeile {loose[0]})."
        )
    by_xref = {r.xref: r for r in records if r.xref}
    return GedcomFile(
        records=records, encoding=encoding, problems=problems, by_xref=by_xref, version=version
    )

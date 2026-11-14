"""Ordnerverwaltung für mehrere Stammbäume (Plan 10).

Jeder Baum ist ein Ordner unter data/baeume/<id>/ mit baum.json ({"name": …}), Datenbank,
Fotos und Sicherungen. Die Baum-ID ist der Ordnername (lesbarer Teil + Zufallskennung).
Umbenennen schreibt zuerst nur baum.json; der Ordner folgt dem Namen danach mit sync_folder
(Wunschliste 6), die Kennung bleibt. Sperrt Windows den Ordner, bleibt er vorerst, wie er ist –
sync_folder zieht ihn beim nächsten Öffnen nach; gemerkt werden muss dafür nichts, weil sich der
richtige Ordnername jederzeit aus Name und Kennung ergibt.
Dieses Modul kennt nur das Dateisystem, keine Datenbank und kein Web.
"""

import json
import logging
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from stammbaum.config import Settings, TreePaths
from stammbaum.errors import DomainError, NotFoundError

log = logging.getLogger(__name__)

DEFAULT_TREE_NAME = "Mein Stammbaum"
# Nur ein Baum mit genau diesem Namen wird von „Testfamilie laden“ ersetzt (Plan 11).
TEST_TREE_NAME = "Testfamilie"
NAME_FILE = "baum.json"
MAX_NAME_LENGTH = 60
SLUG_LENGTH = 30
# Nur so geformte IDs werden überhaupt als Pfad verwendet (Schutz gegen "..", "C:", "a/b").
_TREE_ID = re.compile(r"^[a-z0-9-]{1,40}$")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


@dataclass(frozen=True)
class TreeInfo:
    id: str
    name: str
    path: Path


def slugify(name: str) -> str:
    """Lesbarer Teil des Ordnernamens: klein, Umlaute umschreiben, Rest zu Bindestrichen."""
    text = name.lower().translate(_UMLAUTS)
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:SLUG_LENGTH].strip("-")
    return slug or "baum"


def validate_name(name: str, existing: list[str]) -> str:
    """Liefert den bereinigten Namen. existing: Namen der ANDEREN Bäume."""
    cleaned = name.strip()
    if not cleaned or len(cleaned) > MAX_NAME_LENGTH:
        raise DomainError(
            "invalid_name", f"Der Name muss 1 bis {MAX_NAME_LENGTH} Zeichen lang sein."
        )
    if cleaned.casefold() in {other.casefold() for other in existing}:
        raise DomainError("name_taken", f"Einen Stammbaum „{cleaned}“ gibt es schon.")
    return cleaned


def _read_name(folder: Path) -> str | None:
    try:
        data = json.loads((folder / NAME_FILE).read_text("utf-8"))
    except (OSError, ValueError):
        return None
    name = data.get("name") if isinstance(data, dict) else None
    return name if isinstance(name, str) and name.strip() else None


def _write_json(path: Path, data: dict) -> None:
    """Atomar: erst temporäre Datei, dann ersetzen – nie eine halb geschriebene Datei."""
    tmp = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    os.replace(tmp, path)


def list_trees(root: Settings) -> list[TreeInfo]:
    """Alle Bäume, sortiert nach Name. Ordner ohne lesbare baum.json werden übersprungen."""
    if not root.trees_dir.is_dir():
        return []
    trees = []
    for folder in root.trees_dir.iterdir():
        if not folder.is_dir() or not _TREE_ID.match(folder.name):
            continue
        name = _read_name(folder)
        if name is None:
            log.warning("Ordner ohne gültige %s übersprungen: %s", NAME_FILE, folder)
            continue
        trees.append(TreeInfo(id=folder.name, name=name, path=folder))
    return sorted(trees, key=lambda tree: (tree.name.casefold(), tree.id))


def get_tree(root: Settings, tree_id: str) -> TreeInfo:
    if _TREE_ID.match(tree_id):
        folder = root.trees_dir / tree_id
        # resolve-Vergleich zusätzlich zur Regex: der Ordner muss direkt in baeume/ liegen.
        if folder.is_dir() and folder.resolve().parent == root.trees_dir.resolve():
            name = _read_name(folder)
            if name is not None:
                return TreeInfo(id=tree_id, name=name, path=folder)
    raise NotFoundError("Stammbaum", tree_id)


def create_tree(root: Settings, name: str) -> TreeInfo:
    """Legt Ordner + baum.json an. Die Datenbank entsteht erst beim Öffnen (Migration)."""
    cleaned = validate_name(name, [tree.name for tree in list_trees(root)])
    root.trees_dir.mkdir(parents=True, exist_ok=True)
    while True:
        tree_id = f"{slugify(cleaned)}-{secrets.token_hex(2)}"
        folder = root.trees_dir / tree_id
        try:
            folder.mkdir()
            break
        except FileExistsError:
            continue  # Kennung schon vergeben – neue würfeln
    _write_json(folder / NAME_FILE, {"name": cleaned})
    return TreeInfo(id=tree_id, name=cleaned, path=folder)


def rename_tree(root: Settings, tree_id: str, name: str) -> TreeInfo:
    tree = get_tree(root, tree_id)
    others = [other.name for other in list_trees(root) if other.id != tree.id]
    cleaned = validate_name(name, others)
    _write_json(tree.path / NAME_FILE, {"name": cleaned})
    return TreeInfo(id=tree.id, name=cleaned, path=tree.path)


_SUFFIX = re.compile(r"^[0-9a-f]{4}$")


def folder_id_for(tree: TreeInfo) -> str:
    """Ordnername, der zum Baumnamen passt: lesbarer Teil neu, Kennung am Ende bleibt.
    Ohne erkennbare Kennung (sollte es nicht geben) bleibt der Ordner, wie er ist."""
    head, _, suffix = tree.id.rpartition("-")
    if not head or not _SUFFIX.match(suffix):
        return tree.id
    return f"{slugify(tree.name)}-{suffix}"


def _move_folder(src: Path, dst: Path) -> None:
    src.rename(dst)


def sync_folder(root: Settings, tree: TreeInfo) -> TreeInfo:
    """Benennt den Ordner nach dem Baumnamen um. Der Baum darf dabei nicht geöffnet sein.
    Geht es nicht (Windows hält eine Datei fest, Zielname belegt), bleibt alles, wie es ist –
    beim nächsten Versuch klappt es dann vielleicht."""
    target = folder_id_for(tree)
    if target == tree.id:
        return tree
    dest = root.trees_dir / target
    if dest.exists():
        log.warning("Ordner %s ist schon belegt – %s bleibt, wie er ist.", dest, tree.path)
        return tree
    try:
        _move_folder(tree.path, dest)
    except OSError as exc:
        log.warning("Ordner %s ließ sich nicht umbenennen (%s) – später.", tree.path, exc)
        return tree
    log.info("Ordner %s umbenannt in %s", tree.path.name, target)
    return TreeInfo(id=target, name=tree.name, path=dest)


def read_last(root: Settings) -> str | None:
    """ID des zuletzt geöffneten Baums; None bei fehlender oder kaputter programm.json."""
    try:
        data = json.loads(root.program_file.read_text("utf-8"))
    except (OSError, ValueError):
        return None
    last = data.get("zuletzt") if isinstance(data, dict) else None
    return last if isinstance(last, str) else None


def write_last(root: Settings, tree_id: str) -> None:
    root.data_dir.mkdir(parents=True, exist_ok=True)
    _write_json(root.program_file, {"zuletzt": tree_id})


def resolve_start_tree(root: Settings) -> TreeInfo:
    """Zuletzt geöffneter Baum; sonst der erste der Liste; gibt es keinen, ein neuer leerer."""
    last = read_last(root)
    if last is not None:
        try:
            return get_tree(root, last)
        except NotFoundError:
            log.warning("Zuletzt geöffneter Stammbaum %r fehlt – nehme den ersten.", last)
    trees = list_trees(root)
    return trees[0] if trees else create_tree(root, DEFAULT_TREE_NAME)


# --- Einmaliger Umzug der alten Ablage (bis Plan 9 lag alles direkt in data/) ---------------

LEGACY_DB = "stammbaum.db"
# Reihenfolge zählt: die Datenbank zuletzt – solange sie noch in data/ liegt, gilt der Umzug als
# unvollständig und wird beim nächsten Start fortgesetzt. SQLite-Begleitdateien (nach einem
# Absturz evtl. vorhanden) wandern vor der Datenbank mit, sonst ginge eine Transaktion verloren.
_LEGACY_ITEMS = (
    "photos",
    "backups",
    "stammbaum.db-journal",
    "stammbaum.db-wal",
    "stammbaum.db-shm",
    LEGACY_DB,
)


def migrate_legacy_layout(root: Settings) -> TreeInfo | None:
    """Verschiebt eine alte Ablage (data/stammbaum.db, photos/, backups/) in den ersten Baum.

    Liefert den Baum oder None, wenn nichts umzuziehen war. Nur Umbenennen auf demselben
    Laufwerk, kein Kopieren, nichts wird gelöscht oder überschrieben. Vorher entsteht eine
    ZIP-Sicherung „vor-umzug“ (wandert mit in den Baum). Läuft unter dem Doppelstart-Schutz.
    """
    if not (root.data_dir / LEGACY_DB).is_file():
        return None

    trees = list_trees(root)
    if not trees:
        _backup_legacy(root)
        target = create_tree(root, DEFAULT_TREE_NAME)
    elif len(trees) == 1 and not (trees[0].path / LEGACY_DB).exists():
        target = trees[0]  # ein früherer Umzug wurde unterbrochen – zu Ende führen
    else:
        raise DomainError(
            "legacy_conflict",
            f"In {root.data_dir} liegt noch eine alte Datenbank, es gibt aber schon "
            "Stammbäume. Bitte von Hand klären – es wurde nichts verschoben.",
        )

    moves = [
        (root.data_dir / item, target.path / item)
        for item in _LEGACY_ITEMS
        if (root.data_dir / item).exists()
    ]
    # Erst alles prüfen, dann verschieben: ein Konflikt darf keinen halben Umzug hinterlassen.
    blocked = [str(dest) for _, dest in moves if dest.exists()]
    if blocked:
        raise DomainError(
            "legacy_conflict",
            "Umzug in den ersten Stammbaum nicht möglich, im Ziel liegt schon: "
            + ", ".join(blocked)
            + ". Es wurde nichts verschoben.",
        )
    for source, dest in moves:
        source.rename(dest)
        log.info("Umgezogen: %s -> %s", source, dest)
    write_last(root, target.id)
    return target


def _backup_legacy(root: Settings) -> None:
    # Späte Importe: der Rest dieses Moduls kommt ohne Datenbank aus.
    from stammbaum.db.session import make_engine
    from stammbaum.services.backup import create_backup

    engine = make_engine(f"sqlite:///{(root.data_dir / LEGACY_DB).as_posix()}")
    try:
        path = create_backup(
            engine, root.data_dir / "backups", root.data_dir / "photos", reason="vor-umzug"
        )
    finally:
        engine.dispose()  # Windows: Datei muss für das Verschieben frei sein
    log.info("Sicherung vor dem Umzug: %s", path)


def current_tree_paths(root: Settings) -> TreePaths:
    """Pfade des Baums, den das Programm beim Start öffnen würde – für Werkzeuge ohne laufendes
    Programm (seed, alembic von Hand). Führt dafür auch einen ausstehenden Umzug aus."""
    migrate_legacy_layout(root)
    return TreePaths(resolve_start_tree(root).path)

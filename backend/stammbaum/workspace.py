"""Der geöffnete Stammbaum und der Wechsel im laufenden Betrieb (Plan 10).

Ein Workspace bündelt alles, was eine Anfrage für EINEN Baum braucht (Pfade, Engine,
Sessionmaker) und ist unveränderlich. Der TreeManager tauscht beim Wechsel nur die Referenz
aus – eine Anfrage, die sich ihren Workspace zu Beginn geholt hat, arbeitet mit genau diesem
Baum zu Ende und kann nie in einen anderen schreiben.
"""

import logging
import secrets
import shutil
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from send2trash import send2trash
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from stammbaum.config import Settings, TreePaths
from stammbaum.db.migrate import database_revision, head_revision, upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.errors import DomainError
from stammbaum.services import testfamily
from stammbaum.services.backup import create_backup
from stammbaum.services.gedcom_import import ImportReport, import_gedcom
from stammbaum.services.gedcom_media import MediaSource, open_import_source
from stammbaum.services.gedcom_read import GedcomFile, read_gedcom
from stammbaum.services.restore import prepare_checked_copy, replace_tree_data
from stammbaum.trees import (
    TEST_TREE_NAME,
    TreeInfo,
    create_tree,
    get_tree,
    list_trees,
    migrate_legacy_layout,
    rename_tree,
    resolve_start_tree,
    sync_folder,
    write_last,
)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Workspace:
    tree: TreeInfo
    paths: TreePaths
    engine: Engine
    sessionmaker: sessionmaker[Session]


def backup_before_update(paths: TreePaths) -> Path | None:
    """Sicherung, bevor eine neue Programmversion die Datenbank umbaut (Anlass „vor-update“).

    Eine Migration kann Daten umformen (Plan 19: Ortstexte → Orte); mit der Sicherung lässt sich
    der alte Stand zurückholen – auch für die alte Programmversion. Keine Sicherung bei einem
    neuen, leeren Baum oder wenn die Datenbank schon aktuell ist.
    """
    revision = database_revision(paths.db_path)
    if revision is None or revision == head_revision():
        return None
    engine = make_engine(paths.db_url)
    try:
        return create_backup(engine, paths.backup_dir, paths.photo_dir, reason="vor-update")
    finally:
        engine.dispose()


def open_workspace(tree: TreeInfo) -> Workspace:
    """Bringt die Datenbank des Baums auf den neuesten Stand und öffnet sie."""
    paths = TreePaths(tree.path)
    backup_before_update(paths)
    upgrade_to_head(paths.db_url)  # legt eine fehlende Datenbank an (neuer, leerer Baum)
    engine = make_engine(paths.db_url)
    return Workspace(tree=tree, paths=paths, engine=engine, sessionmaker=sessionmaker(engine))


def _build_from_gedcom(
    work_dir: Path, source: Path, *, folder: bool
) -> tuple[TreePaths, ImportReport]:
    """Datenbank (aktuelles Schema) + Fotoordner in work_dir, gefüllt aus der Datei.

    `source`: .ged, ZIP oder GEDZIP (am Inhalt erkannt). `folder`: Liegt eine lose .ged an ihrem
    echten Ort (Dialog) – dann kommen Fotos aus ihrem Ordner (Plan 14)."""
    with open_import_source(source, folder=folder) as (data, media):
        try:
            file = read_gedcom(data)
        except ValueError as exc:
            raise DomainError("invalid_gedcom", str(exc)) from exc
        if not file.records_of("INDI"):
            raise DomainError("gedcom_empty", "Die GEDCOM-Datei enthält keine Personen.")
        work_dir.mkdir(parents=True)
        paths = TreePaths(work_dir)
        paths.photo_dir.mkdir()
        return paths, _import_into(paths, file, media)


def _import_into(paths: TreePaths, file: GedcomFile, media: MediaSource) -> ImportReport:
    upgrade_to_head(paths.db_url)
    engine = make_engine(paths.db_url)
    try:
        with Session(engine) as session:
            report = import_gedcom(session, file, media=media, photo_dir=paths.photo_dir)
            session.commit()
    except Exception as exc:
        log.exception("GEDCOM-Import fehlgeschlagen")
        raise DomainError(
            "gedcom_import_failed",
            f"Die GEDCOM-Datei konnte nicht übernommen werden ({exc}). Es wurde nichts angelegt.",
        ) from exc
    finally:
        engine.dispose()  # Windows: Datei muss für das Verschieben frei sein
    return report


class TreeManager:
    """Hält den geöffneten Baum. on_open wird nach dem Start und nach jedem Wechsel mit dem
    neuen Baum aufgerufen (Fenstertitel)."""

    def __init__(self, root: Settings, on_open: Callable[[TreeInfo], None] | None = None) -> None:
        self._root = root
        self._on_open = on_open
        self._lock = threading.Lock()
        root.data_dir.mkdir(parents=True, exist_ok=True)
        migrate_legacy_layout(root)
        # Ordner, die beim letzten Umbenennen gesperrt waren, ziehen hier nach (Wunschliste 6).
        tree = sync_folder(root, resolve_start_tree(root))
        self._current = open_workspace(tree)
        write_last(root, tree.id)
        self._notify(tree)

    @property
    def current(self) -> Workspace:
        return self._current

    def switch(self, tree_id: str) -> Workspace:
        """Öffnet einen anderen Baum. Erst wenn er vollständig geöffnet ist, wird umgeschaltet;
        scheitert das Öffnen, bleibt der bisherige Baum offen."""
        with self._lock:
            return self._switch_locked(tree_id)

    def _switch_locked(self, tree_id: str) -> Workspace:
        """Kern von switch – der Aufrufer hält die Sperre (auch load_testfamily)."""
        tree = get_tree(self._root, tree_id)  # NotFoundError → 404
        if tree.id == self._current.tree.id:
            return self._current
        tree = sync_folder(self._root, tree)  # noch zu: Ordner darf jetzt umziehen
        try:
            new = open_workspace(tree)
        except Exception as exc:
            log.exception("Stammbaum %s ließ sich nicht öffnen", tree.path)
            raise DomainError(
                "tree_open_failed",
                f"Der Stammbaum „{tree.name}“ ließ sich nicht öffnen (Datenbank beschädigt "
                "oder aus einer neueren Programmversion). Der bisherige bleibt geöffnet.",
            ) from exc
        old, self._current = self._current, new
        # Verbindungen, die eine laufende Anfrage noch hält, werden nach deren Ende
        # geschlossen – dispose bricht nichts ab.
        old.engine.dispose()
        write_last(self._root, tree.id)
        self._notify(tree)
        return new

    def rename(self, tree_id: str, name: str) -> TreeInfo:
        """Benennt einen Baum um; der Ordner folgt dem Namen (Wunschliste 6). Den geöffneten
        Baum schließt das kurz, benennt den Ordner um und öffnet ihn wieder – wie ein Wechsel.
        Sperrt Windows den Ordner, bleibt er vorerst (sync_folder beim nächsten Öffnen)."""
        with self._lock:
            tree = rename_tree(self._root, tree_id, name)
            if tree.id != self._current.tree.id:
                return sync_folder(self._root, tree)
            old = self._current
            # Danach ist die Datenbankdatei frei, sobald laufende Anfragen fertig sind. Die
            # Engine bleibt benutzbar – dispose leert nur den Verbindungs-Pool.
            old.engine.dispose()
            moved = sync_folder(self._root, tree)
            if moved.id == tree.id:
                self._current = replace(old, tree=tree)
            else:
                try:
                    self._current = open_workspace(moved)
                except Exception:
                    log.exception("Umbenannter Stammbaum %s ließ sich nicht öffnen", moved.path)
                    moved.path.rename(tree.path)  # zurück – der alte Workspace gilt weiter
                    self._current = replace(old, tree=tree)
                    moved = tree
                write_last(self._root, moved.id)
            self._notify(moved)
            return moved

    def create_from_backup(self, name: str, zip_path: Path) -> TreeInfo:
        """Neuer Baum aus einer Sicherung (ZIP). Dieselbe Prüfkette wie beim Wiederherstellen;
        die Struktur wird mit dem geöffneten Baum verglichen (beide auf aktuellem Stand).
        Scheitert etwas, bleibt kein Baumordner zurück. Öffnet den Baum nicht."""
        with self._lock:
            tree = create_tree(self._root, name)
            work_dir = tree.path / f"restore-{secrets.token_hex(4)}"
            try:
                db_path = prepare_checked_copy(zip_path, work_dir, self._current.engine)
                paths = TreePaths(tree.path)
                db_path.rename(paths.db_path)
                (work_dir / "photos").rename(paths.photo_dir)
                shutil.rmtree(work_dir, ignore_errors=True)
            except BaseException:
                shutil.rmtree(tree.path, ignore_errors=True)
                raise
            return tree

    def create_from_gedcom(
        self, name: str, gedcom_path: Path, *, folder: bool = False
    ) -> tuple[TreeInfo, ImportReport]:
        """Neuer Baum aus einer GEDCOM-Datei (Plan 12). Gebaut wird in einem Arbeitsordner im
        neuen Baumordner; scheitert etwas, bleibt kein Baumordner zurück. Öffnet den Baum nicht.
        `folder`: Fotos aus dem Ordner einer losen .ged (Plan 14) – nur für Dateien aus dem
        Dialog, nie für Hochgeladenes."""
        with self._lock:
            tree = create_tree(self._root, name)
            work_dir = tree.path / f"gedcom-{secrets.token_hex(4)}"
            try:
                built, report = _build_from_gedcom(work_dir, gedcom_path, folder=folder)
                paths = TreePaths(tree.path)
                built.db_path.rename(paths.db_path)
                built.photo_dir.rename(paths.photo_dir)
                shutil.rmtree(work_dir, ignore_errors=True)
            except BaseException:
                shutil.rmtree(tree.path, ignore_errors=True)
                raise
            return tree, report

    def delete(self, tree_id: str, confirm_name: str) -> None:
        """Löscht einen NICHT geöffneten Baum: erst ZIP-Sicherung nach geloeschte-baeume/, dann
        den Ordner in den Papierkorb. confirm_name muss (nach trim) genau der Name sein."""
        with self._lock:
            tree = get_tree(self._root, tree_id)
            if tree.id == self._current.tree.id:
                raise DomainError(
                    "tree_is_open",
                    "Der geöffnete Stammbaum kann nicht gelöscht werden. "
                    "Bitte zuerst einen anderen öffnen.",
                )
            if confirm_name.strip() != tree.name:
                raise DomainError(
                    "name_mismatch",
                    "Der eingetippte Name stimmt nicht mit dem Stammbaum überein.",
                )
            paths = TreePaths(tree.path)
            if paths.db_path.is_file():  # nie geöffnete Bäume haben nichts zu sichern
                self._backup_deleted(tree, paths)
            try:
                send2trash(str(tree.path))
            except Exception as exc:
                log.exception("Papierkorb für %s fehlgeschlagen", tree.path)
                raise DomainError(
                    "trash_failed",
                    f"Der Ordner {tree.path} ließ sich nicht in den Papierkorb legen. Die "
                    f"Sicherung liegt in {self._root.deleted_dir}; den Ordner bitte von Hand "
                    "löschen.",
                ) from exc

    def _backup_deleted(self, tree: TreeInfo, paths: TreePaths) -> Path:
        engine = make_engine(paths.db_url)
        try:
            backup = create_backup(engine, self._root.deleted_dir, paths.photo_dir)
        finally:
            engine.dispose()  # Windows: Datei muss für den Papierkorb frei sein
        # „stammbaum-<zeit>.zip“ → „<baum-id>-<zeit>.zip“: man sieht, welcher Baum es war.
        target = backup.with_name(f"{tree.id}-{backup.name.removeprefix('stammbaum-')}")
        backup.rename(target)
        log.info("Sicherung des gelöschten Stammbaums: %s", target)
        return target

    def load_testfamily(self) -> Workspace:
        """Baut die Testfamilie neu und öffnet sie (Plan 11). Gibt es schon einen Baum
        „Testfamilie“, wird NUR dieser ersetzt – vorher Sicherung „vor-testfamilie“; das klappt
        auch, wenn er gerade geöffnet ist. Scheitert der Bau, ändert sich nichts."""
        with self._lock:
            work_dir = self._root.data_dir / f"testfamilie-{secrets.token_hex(4)}"
            try:
                try:
                    built = testfamily.build(work_dir)
                except Exception as exc:
                    log.exception("Testfamilie ließ sich nicht bauen")
                    raise DomainError(
                        "testfamily_failed",
                        f"Die Testfamilie konnte nicht geladen werden ({exc}). "
                        "Es wurde nichts verändert.",
                    ) from exc
                tree = self._put_testfamily(built)
            finally:
                shutil.rmtree(work_dir, ignore_errors=True)
            if tree.id == self._current.tree.id:
                return self._current  # Daten wurden in die geöffnete Datenbank kopiert
            return self._switch_locked(tree.id)

    def _put_testfamily(self, built: TreePaths) -> TreeInfo:
        existing = next(
            (t for t in list_trees(self._root) if t.name.casefold() == TEST_TREE_NAME.casefold()),
            None,
        )
        if existing is None or not TreePaths(existing.path).db_path.is_file():
            tree = existing or create_tree(self._root, TEST_TREE_NAME)
            paths = TreePaths(tree.path)
            built.db_path.rename(paths.db_path)
            if not paths.photo_dir.exists():
                built.photo_dir.rename(paths.photo_dir)
            return tree
        paths = TreePaths(existing.path)
        if existing.id == self._current.tree.id:
            replace_tree_data(
                self._current.engine, paths, built.db_path, built.photo_dir, "vor-testfamilie"
            )
        else:
            upgrade_to_head(paths.db_url)  # alter Baum evtl. älteres Schema: erst angleichen
            engine = make_engine(paths.db_url)
            try:
                replace_tree_data(engine, paths, built.db_path, built.photo_dir, "vor-testfamilie")
            finally:
                engine.dispose()
        return existing

    def close(self) -> None:
        self._current.engine.dispose()

    def _notify(self, tree: TreeInfo) -> None:
        if self._on_open is not None:
            try:
                self._on_open(tree)
            except Exception:  # ein Fenstertitel darf nie einen Wechsel scheitern lassen
                log.exception("Fenstertitel ließ sich nicht setzen")

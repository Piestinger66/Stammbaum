"""Der geöffnete Stammbaum und der Wechsel im laufenden Betrieb (Plan 10).

Ein Workspace bündelt alles, was eine Anfrage für EINEN Baum braucht (Pfade, Engine,
Sessionmaker) und ist unveränderlich. Der TreeManager tauscht beim Wechsel nur die Referenz
aus – eine Anfrage, die sich ihren Workspace zu Beginn geholt hat, arbeitet mit genau diesem
Baum zu Ende und kann nie in einen anderen schreiben.
"""

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from stammbaum.config import Settings, TreePaths
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.errors import DomainError
from stammbaum.trees import (
    TreeInfo,
    get_tree,
    migrate_legacy_layout,
    rename_tree,
    resolve_start_tree,
    write_last,
)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Workspace:
    tree: TreeInfo
    paths: TreePaths
    engine: Engine
    sessionmaker: sessionmaker[Session]


def open_workspace(tree: TreeInfo) -> Workspace:
    """Bringt die Datenbank des Baums auf den neuesten Stand und öffnet sie."""
    paths = TreePaths(tree.path)
    upgrade_to_head(paths.db_url)  # legt eine fehlende Datenbank an (neuer, leerer Baum)
    engine = make_engine(paths.db_url)
    return Workspace(tree=tree, paths=paths, engine=engine, sessionmaker=sessionmaker(engine))


class TreeManager:
    """Hält den geöffneten Baum. on_open wird nach dem Start und nach jedem Wechsel mit dem
    neuen Baum aufgerufen (Fenstertitel)."""

    def __init__(self, root: Settings, on_open: Callable[[TreeInfo], None] | None = None) -> None:
        self._root = root
        self._on_open = on_open
        self._lock = threading.Lock()
        root.data_dir.mkdir(parents=True, exist_ok=True)
        migrate_legacy_layout(root)
        tree = resolve_start_tree(root)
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
            tree = get_tree(self._root, tree_id)  # NotFoundError → 404
            if tree.id == self._current.tree.id:
                return self._current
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
        """Benennt einen Baum um; ist er geöffnet, folgen Workspace und Fenstertitel."""
        with self._lock:
            tree = rename_tree(self._root, tree_id, name)
            if tree.id == self._current.tree.id:
                self._current = replace(self._current, tree=tree)
                self._notify(tree)
            return tree

    def close(self) -> None:
        self._current.engine.dispose()

    def _notify(self, tree: TreeInfo) -> None:
        if self._on_open is not None:
            try:
                self._on_open(tree)
            except Exception:  # ein Fenstertitel darf nie einen Wechsel scheitern lassen
                log.exception("Fenstertitel ließ sich nicht setzen")

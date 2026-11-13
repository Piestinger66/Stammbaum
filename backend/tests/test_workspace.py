"""Geöffneter Baum (Workspace) und Wechsel im laufenden Betrieb (Plan 10, Schritt 3)."""

import sqlite3

import pytest

from stammbaum.config import Settings, TreePaths
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.main import create_app
from stammbaum.trees import create_tree, list_trees, read_last
from stammbaum.workspace import TreeManager


def _names(db_path):
    """Direkt per SQL – unabhängig von der App, damit nichts schöngerechnet wird."""
    con = sqlite3.connect(db_path)
    try:
        return [row[0] for row in con.execute("SELECT given_names FROM person ORDER BY id")]
    finally:
        con.close()


@pytest.fixture
def manager(settings):
    manager = TreeManager(settings)
    yield manager
    manager.close()


def test_manager_opens_start_tree_and_remembers_it(settings):
    titles = []
    manager = TreeManager(settings, on_open=lambda tree: titles.append(tree.name))
    try:
        ws = manager.current
        assert ws.tree.name == "Mein Stammbaum"
        assert ws.paths == TreePaths(ws.tree.path)
        assert ws.paths.db_path.is_file()  # beim Öffnen migriert
        assert read_last(settings) == ws.tree.id
        assert titles == ["Mein Stammbaum"]
    finally:
        manager.close()


def test_manager_moves_legacy_layout_first(settings):
    """Alte Ablage direkt in data/ → wird beim Start zum ersten Baum."""
    from stammbaum.db.migrate import upgrade_to_head

    upgrade_to_head(f"sqlite:///{(settings.data_dir / 'stammbaum.db').as_posix()}")
    manager = TreeManager(settings)
    try:
        assert not (settings.data_dir / "stammbaum.db").exists()
        assert manager.current.paths.db_path.is_file()
    finally:
        manager.close()


def test_switch_writes_only_into_the_open_tree(settings):
    app = create_app(settings)
    from fastapi.testclient import TestClient

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        first = app.state.trees.current
        second = create_tree(settings, "Zweiter")

        client.post("/api/persons", json={"given_names": "Erster", "surname": "A"})
        app.state.trees.switch(second.id)
        client.post("/api/persons", json={"given_names": "Zweiter", "surname": "B"})

        assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Zweiter"]
        assert _names(first.paths.db_path) == ["Erster"]
        assert _names(TreePaths(second.path).db_path) == ["Zweiter"]
        assert read_last(settings) == second.id

        app.state.trees.switch(first.tree.id)
        assert [p["given_names"] for p in client.get("/api/persons").json()] == ["Erster"]
    app.state.trees.close()


def test_switch_to_broken_tree_keeps_old_one(manager, settings):
    old = manager.current
    broken = create_tree(settings, "Kaputt")
    TreePaths(broken.path).db_path.write_bytes(b"das ist keine Datenbank" * 100)

    with pytest.raises(DomainError) as exc:
        manager.switch(broken.id)
    assert exc.value.code == "tree_open_failed"
    assert manager.current is old
    assert read_last(settings) == old.tree.id
    with old.sessionmaker() as session:  # alter Baum weiter benutzbar
        session.connection().exec_driver_sql("SELECT 1")


def test_switch_to_unknown_tree(manager):
    with pytest.raises(NotFoundError):
        manager.switch("gibt-es-nicht-0000")


def test_switch_to_open_tree_changes_nothing(manager):
    ws = manager.current
    assert manager.switch(ws.tree.id) is ws


def test_switch_reports_new_name(settings):
    titles = []
    manager = TreeManager(settings, on_open=lambda tree: titles.append(tree.name))
    try:
        manager.switch(create_tree(settings, "Testfamilie").id)
        assert titles == ["Mein Stammbaum", "Testfamilie"]
    finally:
        manager.close()


def test_create_app_sets_window_title(tmp_path):
    titles = []
    app = create_app(Settings(data_dir=tmp_path), set_window_title=titles.append)
    try:
        assert titles == ["Mein Stammbaum – Stammbaum"]
        assert [t.name for t in list_trees(Settings(data_dir=tmp_path))] == ["Mein Stammbaum"]
    finally:
        app.state.trees.close()


def test_photos_land_in_open_tree(settings):
    app = create_app(settings)
    from fastapi.testclient import TestClient

    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            second = create_tree(settings, "Zweiter")
            app.state.trees.switch(second.id)
            assert app.state.trees.current.paths.photo_dir == TreePaths(second.path).photo_dir
            # Sicherung per API landet im Sicherungsordner des geöffneten Baums
            assert client.post("/api/backup").status_code == 200
            assert list(TreePaths(second.path).backup_dir.glob("stammbaum-*.zip"))
    finally:
        app.state.trees.close()

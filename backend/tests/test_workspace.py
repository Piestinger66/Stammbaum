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
    from apiclient import api_client

    with api_client(app) as client:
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
        assert titles == ["Mein Stammbaum – Ahnengrün"]
        assert [t.name for t in list_trees(Settings(data_dir=tmp_path))] == ["Mein Stammbaum"]
    finally:
        app.state.trees.close()


def test_photos_land_in_open_tree(settings):
    app = create_app(settings)
    from apiclient import api_client

    try:
        with api_client(app) as client:
            second = create_tree(settings, "Zweiter")
            app.state.trees.switch(second.id)
            assert app.state.trees.current.paths.photo_dir == TreePaths(second.path).photo_dir
            # Sicherung per API landet im Sicherungsordner des geöffneten Baums
            assert client.post("/api/backup").status_code == 200
            assert list(TreePaths(second.path).backup_dir.glob("stammbaum-*.zip"))
    finally:
        app.state.trees.close()


# --- Ordnername folgt dem Baumnamen (Wunschliste 6) -----------------------------------------


def _locked(src, dst):
    raise PermissionError("Datei wird von einem anderen Prozess verwendet")


def test_rename_open_tree_moves_folder_and_keeps_data(settings):
    from apiclient import api_client

    titles = []
    app = create_app(settings, set_window_title=titles.append)
    try:
        with api_client(app) as client:
            old = app.state.trees.current
            client.post("/api/persons", json={"given_names": "Erster", "surname": "A"})

            renamed = app.state.trees.rename(old.tree.id, "Familie Müller")

            suffix = old.tree.id.rsplit("-", 1)[1]
            assert renamed.id == f"familie-mueller-{suffix}"
            assert not old.tree.path.exists()
            ws = app.state.trees.current
            assert ws.tree == renamed and ws.paths == TreePaths(renamed.path)
            assert read_last(settings) == renamed.id
            assert titles[-1] == "Familie Müller – Ahnengrün"
            # Daten weiter da und weiter beschreibbar – jetzt im neuen Ordner
            client.post("/api/persons", json={"given_names": "Zweiter", "surname": "B"})
            assert _names(ws.paths.db_path) == ["Erster", "Zweiter"]
    finally:
        app.state.trees.close()


def test_rename_closed_tree_moves_folder_at_once(manager, settings):
    other = create_tree(settings, "Anderer")
    renamed = manager.rename(other.id, "Noch anderer")
    assert renamed.id.startswith("noch-anderer-") and renamed.path.is_dir()
    assert not other.path.exists()
    assert manager.current.tree.name == "Mein Stammbaum"  # geöffneter Baum unberührt


def test_rename_open_tree_with_locked_folder_follows_on_next_start(settings, monkeypatch):
    manager = TreeManager(settings)
    try:
        old = manager.current
        monkeypatch.setattr("stammbaum.trees._move_folder", _locked)
        renamed = manager.rename(old.tree.id, "Familie")
        # Ordner bleibt vorerst, der Name gilt aber schon; der Baum bleibt benutzbar
        assert renamed.id == old.tree.id and renamed.name == "Familie"
        assert manager.current.tree == renamed
        with manager.current.sessionmaker() as session:
            session.connection().exec_driver_sql("SELECT 1")
    finally:
        manager.close()

    monkeypatch.undo()
    manager = TreeManager(settings)  # nächster Programmstart
    try:
        assert manager.current.tree.id.startswith("familie-")
        assert manager.current.tree.path.is_dir() and not old.tree.path.exists()
        assert read_last(settings) == manager.current.tree.id
    finally:
        manager.close()


def test_switch_pulls_folder_name_of_tree_renamed_while_locked(manager, settings, monkeypatch):
    other = create_tree(settings, "Anderer")
    monkeypatch.setattr("stammbaum.trees._move_folder", _locked)
    manager.rename(other.id, "Neuer Name")
    monkeypatch.undo()

    ws = manager.switch(other.id)  # Frontend kennt noch die alte ID
    assert ws.tree.id.startswith("neuer-name-") and ws.tree.path.is_dir()
    assert read_last(settings) == ws.tree.id
    assert [t.id for t in list_trees(settings) if t.name == "Neuer Name"] == [ws.tree.id]


# --- Sicherung vor einem Datenbank-Update (Plan 19) -------------------------------------------


def _tree_at_revision(tmp_path, revision):
    from alembic import command

    from stammbaum.db.migrate import alembic_config
    from stammbaum.trees import TreeInfo

    paths = TreePaths(tmp_path / "baum")
    paths.data_dir.mkdir()
    command.upgrade(alembic_config(paths.db_url), revision)
    return TreeInfo(id="baum", name="Baum", path=paths.data_dir), paths


def _backups(paths):
    return sorted(p.name for p in paths.backup_dir.iterdir()) if paths.backup_dir.is_dir() else []


def test_older_database_is_backed_up_before_update(tmp_path):
    from stammbaum.workspace import open_workspace

    tree, paths = _tree_at_revision(tmp_path, "c3a7e5d2b918")  # Stand vor Plan 19
    con = sqlite3.connect(paths.db_path)
    con.execute(
        "INSERT INTO person (id, given_names, surname, sex, deceased, birth_place)"
        " VALUES (1, 'Karl', '', 'M', 0, 'Ried')"
    )
    con.commit()
    con.close()

    workspace = open_workspace(tree)
    workspace.engine.dispose()

    (backup,) = _backups(paths)
    assert backup.endswith("-vor-update.zip")
    # Die Sicherung enthält den alten Stand – mit dem Ort noch als Text.
    import zipfile

    with zipfile.ZipFile(paths.backup_dir / backup) as archive:
        (tmp_path / "check.db").write_bytes(archive.read("stammbaum.db"))
    con = sqlite3.connect(tmp_path / "check.db")
    assert con.execute("SELECT birth_place FROM person").fetchone() == ("Ried",)
    assert con.execute("SELECT version_num FROM alembic_version").fetchone() == ("c3a7e5d2b918",)
    con.close()


def test_no_backup_when_database_is_current_or_new(tmp_path):
    from stammbaum.workspace import open_workspace

    tree, paths = _tree_at_revision(tmp_path, "head")
    open_workspace(tree).engine.dispose()
    assert _backups(paths) == []

    from stammbaum.trees import TreeInfo

    new = TreePaths(tmp_path / "neu")
    new.data_dir.mkdir()
    open_workspace(TreeInfo(id="neu", name="Neu", path=new.data_dir)).engine.dispose()
    assert _backups(new) == []
    assert new.db_path.is_file()  # neuer Baum wurde angelegt

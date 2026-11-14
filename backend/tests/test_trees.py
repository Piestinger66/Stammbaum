"""Ordnerverwaltung für mehrere Stammbäume (Plan 10, Schritt 1) – nur Dateisystem."""

import json

import pytest

from stammbaum.config import Settings, TreePaths
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.trees import (
    DEFAULT_TREE_NAME,
    create_tree,
    folder_id_for,
    get_tree,
    list_trees,
    read_last,
    rename_tree,
    resolve_start_tree,
    slugify,
    sync_folder,
    validate_name,
    write_last,
)


@pytest.fixture
def root(tmp_path):
    return Settings(data_dir=tmp_path)


# --- Pfade -----------------------------------------------------------------------------------


def test_tree_paths_match_old_layout(tmp_path):
    paths = TreePaths(tmp_path / "baum")
    assert paths.data_dir == tmp_path / "baum"
    assert paths.db_path == tmp_path / "baum" / "stammbaum.db"
    assert paths.db_url == f"sqlite:///{(tmp_path / 'baum' / 'stammbaum.db').as_posix()}"
    assert paths.photo_dir == tmp_path / "baum" / "photos"
    assert paths.backup_dir == tmp_path / "baum" / "backups"


def test_root_settings_know_shared_places(root, tmp_path):
    assert root.trees_dir == tmp_path / "baeume"
    assert root.deleted_dir == tmp_path / "geloeschte-baeume"
    assert root.program_file == tmp_path / "programm.json"


# --- Namen -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Meine Familie", "meine-familie"),
        ("Großeltern Müller-Öztürk", "grosseltern-mueller-oeztuerk"),
        ("  Ä!!b  ", "ae-b"),
        ("???", "baum"),
        ("", "baum"),
        ("x" * 50, "x" * 30),
    ],
)
def test_slugify(name, slug):
    assert slugify(name) == slug


def test_validate_name_trims():
    assert validate_name("  Testfamilie ", []) == "Testfamilie"


@pytest.mark.parametrize("name", ["", "   ", "x" * 61])
def test_validate_name_rejects_empty_or_long(name):
    with pytest.raises(DomainError) as exc:
        validate_name(name, [])
    assert exc.value.code == "invalid_name"


def test_validate_name_rejects_duplicate_ignoring_case():
    with pytest.raises(DomainError) as exc:
        validate_name("meine familie", ["Meine Familie"])
    assert exc.value.code == "name_taken"


# --- Anlegen, Liste, Umbenennen -----------------------------------------------------------


def test_create_tree_makes_folder_with_name_file(root):
    tree = create_tree(root, "Meine Familie")
    assert tree.name == "Meine Familie"
    assert tree.path == root.trees_dir / tree.id
    assert tree.id.startswith("meine-familie-")
    assert len(tree.id) == len("meine-familie-") + 4
    assert json.loads((tree.path / "baum.json").read_text("utf-8")) == {"name": "Meine Familie"}
    # Die Datenbank entsteht erst beim Öffnen (Migration).
    assert not TreePaths(tree.path).db_path.exists()


def test_create_tree_rejects_duplicate(root):
    create_tree(root, "Meine Familie")
    with pytest.raises(DomainError):
        create_tree(root, "MEINE FAMILIE")


def test_list_trees_sorted_by_name(root):
    create_tree(root, "Zweig")
    create_tree(root, "anfang")
    create_tree(root, "Mitte")
    assert [t.name for t in list_trees(root)] == ["anfang", "Mitte", "Zweig"]


def test_list_trees_empty_without_folder(root):
    assert list_trees(root) == []


def test_list_trees_skips_broken_folders(root):
    good = create_tree(root, "Gut")
    (root.trees_dir / "ohne-datei").mkdir()
    broken = root.trees_dir / "kaputt-0000"
    broken.mkdir()
    (broken / "baum.json").write_text("{kein json", "utf-8")
    (root.trees_dir / "lose-datei.txt").write_text("x", "utf-8")
    assert [t.id for t in list_trees(root)] == [good.id]


def test_rename_tree_keeps_folder(root):
    tree = create_tree(root, "Alt")
    renamed = rename_tree(root, tree.id, "Neu")
    assert renamed.id == tree.id and renamed.path == tree.path
    assert renamed.name == "Neu"
    assert get_tree(root, tree.id).name == "Neu"


def test_rename_tree_to_own_name_in_other_case_is_allowed(root):
    tree = create_tree(root, "familie")
    assert rename_tree(root, tree.id, "Familie").name == "Familie"


def test_rename_tree_rejects_name_of_other_tree(root):
    create_tree(root, "Eins")
    tree = create_tree(root, "Zwei")
    with pytest.raises(DomainError):
        rename_tree(root, tree.id, "eins")


@pytest.mark.parametrize("tree_id", ["..", "../baeume", "a/b", "a\\b", "C:", "gibt-es-nicht", ""])
def test_get_tree_rejects_invalid_ids(root, tree_id):
    create_tree(root, "Vorhanden")
    with pytest.raises(NotFoundError):
        get_tree(root, tree_id)


# --- Zuletzt geöffnet, Start-Baum -----------------------------------------------------------


def test_last_tree_roundtrip(root):
    assert read_last(root) is None
    write_last(root, "abc-1234")
    assert read_last(root) == "abc-1234"
    assert not list(root.data_dir.glob("*.tmp"))  # atomar geschrieben, nichts übrig


def test_read_last_ignores_broken_file(root):
    root.program_file.write_text("kaputt", "utf-8")
    assert read_last(root) is None


def test_start_tree_is_last_opened(root):
    create_tree(root, "Anfang")
    second = create_tree(root, "Zweiter")
    write_last(root, second.id)
    assert resolve_start_tree(root).id == second.id


def test_start_tree_falls_back_to_first_when_last_is_gone(root):
    first = create_tree(root, "Anfang")
    create_tree(root, "Zweiter")
    write_last(root, "geloescht-0000")
    assert resolve_start_tree(root).id == first.id


def test_start_tree_without_program_file_is_first(root):
    create_tree(root, "Zweiter")
    first = create_tree(root, "Anfang")
    assert resolve_start_tree(root).id == first.id


def test_start_tree_creates_default_when_none_exists(root):
    tree = resolve_start_tree(root)
    assert tree.name == DEFAULT_TREE_NAME == "Mein Stammbaum"
    assert [t.id for t in list_trees(root)] == [tree.id]


# --- Einmaliger Umzug der alten Ablage (Schritt 2) -----------------------------------------


def _legacy_layout(root):
    """Alte Ablage wie bis Plan 9: Datenbank, Fotos und Sicherungen direkt im Wurzelordner."""
    import sqlite3

    from stammbaum.db.migrate import upgrade_to_head

    upgrade_to_head(f"sqlite:///{(root.data_dir / 'stammbaum.db').as_posix()}")
    con = sqlite3.connect(root.data_dir / "stammbaum.db")
    con.executescript(
        """
        INSERT INTO person (id, given_names, surname, sex) VALUES (1, 'Vater', '', 'M'),
            (2, 'Mutter', '', 'F'), (3, 'Kind', '', 'U');
        INSERT INTO family (id, partner1_id, partner2_id, kind) VALUES (1, 1, 2, 'marriage');
        INSERT INTO family_child (family_id, child_id, relation, position)
            VALUES (1, 3, 'birth', 0);
        """
    )
    con.commit()
    con.close()
    (root.data_dir / "photos").mkdir()
    (root.data_dir / "photos" / "p1-abcd.jpg").write_bytes(b"foto")
    (root.data_dir / "backups").mkdir()
    (root.data_dir / "backups" / "stammbaum-20261112-054914.zip").write_bytes(b"alt")


def _counts(db):
    import sqlite3

    con = sqlite3.connect(db)
    try:
        return [
            con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("person", "family", "family_child")
        ]
    finally:
        con.close()


def test_migrate_legacy_moves_everything_into_first_tree(root):
    from stammbaum.trees import migrate_legacy_layout

    _legacy_layout(root)
    tree = migrate_legacy_layout(root)

    assert tree is not None and tree.name == DEFAULT_TREE_NAME
    paths = TreePaths(tree.path)
    assert not (root.data_dir / "stammbaum.db").exists()
    assert not (root.data_dir / "photos").exists()
    assert not (root.data_dir / "backups").exists()
    assert _counts(paths.db_path) == [3, 1, 1]  # Daten unverändert, Verknüpfungen inklusive
    assert (paths.photo_dir / "p1-abcd.jpg").read_bytes() == b"foto"
    names = sorted(p.name for p in paths.backup_dir.iterdir())
    assert "stammbaum-20261112-054914.zip" in names
    assert any(name.endswith("-vor-umzug.zip") for name in names)  # Sicherung vorab
    assert read_last(root) == tree.id


def test_migrate_legacy_does_nothing_twice_or_without_old_data(root):
    from stammbaum.trees import migrate_legacy_layout

    assert migrate_legacy_layout(root) is None  # neue Installation
    assert list_trees(root) == []
    _legacy_layout(root)
    first = migrate_legacy_layout(root)
    assert migrate_legacy_layout(root) is None
    assert [t.id for t in list_trees(root)] == [first.id]


def test_migrate_legacy_resumes_after_abort(root):
    """Abbruch nach dem Verschieben der Fotos: der nächste Start führt den Umzug zu Ende."""
    from stammbaum.trees import migrate_legacy_layout

    _legacy_layout(root)
    tree = create_tree(root, DEFAULT_TREE_NAME)
    (root.data_dir / "photos").rename(tree.path / "photos")

    result = migrate_legacy_layout(root)
    assert result is not None and result.id == tree.id
    paths = TreePaths(tree.path)
    assert _counts(paths.db_path) == [3, 1, 1]
    assert (paths.photo_dir / "p1-abcd.jpg").exists()
    assert (paths.backup_dir / "stammbaum-20261112-054914.zip").exists()


def test_migrate_legacy_moves_sqlite_side_files(root):
    from stammbaum.trees import migrate_legacy_layout

    _legacy_layout(root)
    (root.data_dir / "stammbaum.db-journal").write_bytes(b"")
    tree = migrate_legacy_layout(root)
    assert (tree.path / "stammbaum.db-journal").exists()
    assert not (root.data_dir / "stammbaum.db-journal").exists()


def test_migrate_legacy_refuses_when_unclear(root):
    """Alte Datenbank UND schon mehrere Bäume: nicht raten, nichts verschieben."""
    from stammbaum.trees import migrate_legacy_layout

    _legacy_layout(root)
    create_tree(root, "Eins")
    create_tree(root, "Zwei")
    with pytest.raises(DomainError) as exc:
        migrate_legacy_layout(root)
    assert exc.value.code == "legacy_conflict"
    assert (root.data_dir / "stammbaum.db").exists()
    assert (root.data_dir / "photos" / "p1-abcd.jpg").exists()


def test_migrate_legacy_never_overwrites(root):
    """Liegt im Ziel schon etwas Gleichnamiges, bleibt alles, wie es ist."""
    from stammbaum.trees import migrate_legacy_layout

    _legacy_layout(root)
    tree = create_tree(root, DEFAULT_TREE_NAME)
    (tree.path / "photos").mkdir()
    (tree.path / "photos" / "anderes.jpg").write_bytes(b"x")
    with pytest.raises(DomainError) as exc:
        migrate_legacy_layout(root)
    assert exc.value.code == "legacy_conflict"
    assert (root.data_dir / "photos" / "p1-abcd.jpg").exists()
    assert (root.data_dir / "stammbaum.db").exists()


# --- Ordnername folgt dem Baumnamen (Wunschliste 6) -----------------------------------------


def _suffix(tree_id):
    return tree_id.rsplit("-", 1)[1]


def test_folder_id_follows_name_and_keeps_suffix(root):
    tree = create_tree(root, "Mein Stammbaum")
    renamed = rename_tree(root, tree.id, "Familie Müller")
    assert folder_id_for(renamed) == f"familie-mueller-{_suffix(tree.id)}"
    assert folder_id_for(tree) == tree.id


def test_sync_folder_renames_folder(root):
    tree = rename_tree(root, create_tree(root, "Alt").id, "Familie Neu")
    moved = sync_folder(root, tree)
    assert moved.id == f"familie-neu-{_suffix(tree.id)}"
    assert moved.path == root.trees_dir / moved.id and moved.path.is_dir()
    assert not tree.path.exists()
    assert get_tree(root, moved.id).name == "Familie Neu"


def test_sync_folder_leaves_matching_folder_alone(root):
    tree = create_tree(root, "Familie")
    assert sync_folder(root, tree) == tree


def test_sync_folder_never_overwrites_other_folder(root):
    tree = rename_tree(root, create_tree(root, "Alt").id, "Neu")
    taken = root.trees_dir / folder_id_for(tree)
    taken.mkdir()
    assert sync_folder(root, tree) == tree
    assert tree.path.is_dir() and not any(taken.iterdir())


def test_sync_folder_keeps_old_folder_when_windows_locks_it(root, monkeypatch):
    def locked(src, dst):
        raise PermissionError("Datei wird von einem anderen Prozess verwendet")

    monkeypatch.setattr("stammbaum.trees._move_folder", locked)
    tree = rename_tree(root, create_tree(root, "Alt").id, "Neu")
    assert sync_folder(root, tree) == tree
    assert tree.path.is_dir()

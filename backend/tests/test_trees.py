"""Ordnerverwaltung für mehrere Stammbäume (Plan 10, Schritt 1) – nur Dateisystem."""

import json

import pytest

from stammbaum.config import Settings, TreePaths
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.trees import (
    DEFAULT_TREE_NAME,
    create_tree,
    get_tree,
    list_trees,
    read_last,
    rename_tree,
    resolve_start_tree,
    slugify,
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

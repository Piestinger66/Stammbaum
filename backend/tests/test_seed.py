import json
import zipfile
from functools import cache

from stammbaum.config import PROJECT_ROOT
from stammbaum.domain.fuzzy_date import Qualifier
from stammbaum.seed import load_seed, main
from stammbaum.services.families import list_families, parents_lookup
from stammbaum.services.persons import list_persons
from stammbaum.services.warnings import family_warnings, person_warnings

SEED_FILE = PROJECT_ROOT / "seed" / "testfamilie.json"


def load_test_family(session):
    return load_seed(session, json.loads(SEED_FILE.read_text(encoding="utf-8")))


def test_counts(session):
    load_test_family(session)
    assert len(list_persons(session)) == 20
    assert len(list_families(session)) == 8


def test_four_generations(session):
    load_test_family(session)
    parents_of = parents_lookup(session)

    @cache
    def generation(person_id):
        return 1 + max((generation(p) for p in parents_of(person_id)), default=0)

    assert max(generation(p.id) for p in list_persons(session)) == 4


def test_test_data_is_plausible(session):
    load_test_family(session)
    for person in list_persons(session):
        assert person_warnings(session, person) == [], person.given_names
    for family in list_families(session):
        assert family_warnings(session, family) == []


def test_edge_cases_are_present(session):
    ids = load_test_family(session)
    families = list_families(session)
    persons = list_persons(session)

    karl = ids["p05"]
    assert sum(karl in (f.partner1_id, f.partner2_id) for f in families) == 2  # Zweitehe
    assert any(f.kind == "partnership" for f in families)
    assert any(f.partner2_id is None for f in families)  # unbekannter Elternteil
    assert any(link.relation == "adopted" for f in families for link in f.children)
    qualifiers = {
        date.qualifier for p in persons for date in (p.birth_date, p.death_date) if date is not None
    }
    assert {Qualifier.ABOUT, Qualifier.BEFORE, Qualifier.AFTER, Qualifier.BETWEEN} <= qualifiers


def test_main_refuses_to_overwrite_and_backs_up_on_reset(tmp_path, monkeypatch):
    monkeypatch.setenv("STAMMBAUM_DATA_DIR", str(tmp_path))
    assert main([]) == 0
    assert main([]) == 1  # Datenbank nicht leer → Abbruch ohne --reset
    # seed arbeitet im zuletzt geöffneten Stammbaum (Plan 10)
    from stammbaum.config import Settings
    from stammbaum.trees import current_tree_paths

    paths = current_tree_paths(Settings(data_dir=tmp_path))
    photo = paths.photo_dir / "1-abcdef12.jpg"
    photo.parent.mkdir()
    photo.write_bytes(b"bild")
    assert main(["--reset"]) == 0
    backups = list(paths.backup_dir.glob("stammbaum-*.zip"))
    assert len(backups) == 1
    with zipfile.ZipFile(backups[0]) as archive:
        assert "photos/1-abcdef12.jpg" in archive.namelist()  # erst gesichert …
    assert not photo.exists()  # … dann entfernt (gehörte zu den alten Personen)

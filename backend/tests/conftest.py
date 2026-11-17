import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from stammbaum.config import Settings, TreePaths
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.main import create_app
from stammbaum.trees import resolve_start_tree


@pytest.fixture
def settings(tmp_path):
    """Jeder Test bekommt einen eigenen, leeren Wurzel-Datenordner."""
    return Settings(data_dir=tmp_path)


@pytest.fixture
def tree_paths(settings):
    """Pfade des Start-Baums – derselbe Baum, den create_app(settings) öffnet (Plan 10),
    egal ob dieses Fixture vor oder nach `client` angelegt wird."""
    return TreePaths(resolve_start_tree(settings).path)


@pytest.fixture
def client(settings):
    app = create_app(settings)
    # base_url mit 127.0.0.1: Der Server akzeptiert nur lokale Host-Angaben.
    with TestClient(
        app, base_url="http://127.0.0.1:8000", headers={"X-Stammbaum": "1"}
    ) as test_client:
        yield test_client
    app.state.trees.close()


@pytest.fixture
def make_person(client):
    """Legt eine Person über die API an und gibt ihre ID zurück."""

    def _make(given="Test", surname="Person", **fields):
        response = client.post(
            "/api/persons", json={"given_names": given, "surname": surname, **fields}
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return _make


@pytest.fixture
def session(tree_paths):
    """Direkter Datenbankzugriff für Service-Tests."""
    upgrade_to_head(tree_paths.db_url)
    engine = make_engine(tree_paths.db_url)
    with Session(engine) as db_session:
        yield db_session
    engine.dispose()

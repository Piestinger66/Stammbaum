from stammbaum.config import HOST


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_server_only_listens_locally():
    # Sicherheitsrelevant: ohne Anmeldung darf die App nur lokal erreichbar sein.
    assert HOST == "127.0.0.1"


def test_database_file_is_created(client, tree_paths):
    assert tree_paths.db_path.exists()

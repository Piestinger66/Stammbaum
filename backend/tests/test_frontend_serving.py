from fastapi.testclient import TestClient

from stammbaum.config import Settings
from stammbaum.main import create_app


def test_serves_built_frontend(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>Stammbaum</h1>", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dir=dist))
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert "Stammbaum" in client.get("/").text
        assert client.get("/api/health").json() == {"status": "ok"}  # API hat Vorrang
    app.state.engine.dispose()


def test_without_built_frontend_root_is_404(client):
    assert client.get("/").status_code == 404

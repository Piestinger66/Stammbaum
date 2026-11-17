from fastapi.testclient import TestClient

from stammbaum.config import Settings
from stammbaum.main import create_app


def test_serves_built_frontend(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>Stammbaum</h1>", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dir=dist))
    with TestClient(app, base_url="http://127.0.0.1:8000", headers={"X-Stammbaum": "1"}) as client:
        assert "Stammbaum" in client.get("/").text
        assert client.get("/api/health").json() == {"status": "ok"}  # API hat Vorrang
    app.state.trees.close()


def test_without_built_frontend_root_is_404(client):
    assert client.get("/").status_code == 404


def test_favicon_is_the_program_icon(client):
    """Browser-Tab zeigt dasselbe Symbol wie Verknüpfung und Fenster (eine Quelle)."""
    from stammbaum.config import ICON_PATH

    response = client.get("/favicon.ico")
    assert response.status_code == 200
    assert response.headers["content-type"] in ("image/x-icon", "image/vnd.microsoft.icon")
    assert response.content == ICON_PATH.read_bytes()

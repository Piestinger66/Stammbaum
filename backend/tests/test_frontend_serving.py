from apiclient import api_client

from stammbaum.config import Settings
from stammbaum.main import create_app


def test_serves_built_frontend(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<h1>Stammbaum</h1>", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dir=dist))
    with api_client(app) as client:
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


def test_index_html_is_always_revalidated(tmp_path):
    """Nach einem Programm-Update muss das Fenster die neue Oberfläche laden: index.html darf
    nicht aus dem Cache kommen. Die Vite-Dateien unter assets/ tragen einen Hash im Namen und
    dürfen dauerhaft gecacht werden."""
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<h1>Stammbaum</h1>", encoding="utf-8")
    (dist / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dir=dist))
    with api_client(app) as client:
        for path in ("/", "/index.html"):
            assert client.get(path).headers["cache-control"] == "no-cache"
        asset = client.get("/assets/index-abc123.js")
        assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    app.state.trees.close()

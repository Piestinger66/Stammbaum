"""App-Fabrik: erzeugt die FastAPI-Anwendung für ein bestimmtes Datenverzeichnis."""

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

from stammbaum.api import backups, families, files, persons, photos, tree, views
from stammbaum.api import settings as settings_api
from stammbaum.api.files import SaveDialog
from stammbaum.config import ICON_PATH, Settings, load_settings
from stammbaum.db.migrate import upgrade_to_head
from stammbaum.db.session import make_engine
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.security import LOCAL_HOSTS, LocalOriginMiddleware


def create_app(settings: Settings | None = None, save_dialog: SaveDialog | None = None) -> FastAPI:
    """save_dialog: nativer Speichern-Dialog – nur im pywebview-Fenster (window.py)."""
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    upgrade_to_head(settings.db_url)

    engine = make_engine(settings.db_url)
    app = FastAPI(title="Stammbaum")
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine)
    app.state.save_dialog = save_dialog

    # Schutz gegen fremde Webseiten (siehe security.py). Die zuletzt hinzugefügte
    # Middleware läuft zuerst: erst Host prüfen (DNS-Rebinding), dann Origin (CSRF).
    app.add_middleware(LocalOriginMiddleware)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    @app.exception_handler(NotFoundError)
    async def _not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": {"code": "not_found", "message": str(exc)}}
        )

    @app.exception_handler(DomainError)
    async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=422, content={"detail": {"code": exc.code, "message": exc.message}}
        )

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(ICON_PATH, media_type="image/x-icon")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(persons.router)
    app.include_router(photos.router)
    app.include_router(families.router)
    app.include_router(tree.router)
    app.include_router(files.router)
    app.include_router(settings_api.router)
    app.include_router(views.router)
    app.include_router(backups.router)

    if settings.frontend_dir is not None and settings.frontend_dir.is_dir():
        # Zuletzt einbinden: /api/... hat Vorrang vor den statischen Dateien.
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app

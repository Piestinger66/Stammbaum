"""App-Fabrik: erzeugt die FastAPI-Anwendung für ein bestimmtes Datenverzeichnis."""

from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from stammbaum.api import (
    backups,
    families,
    files,
    persons,
    photos,
    places,
    reports,
    research,
    sources,
    tree,
    trees,
    views,
)
from stammbaum.api import settings as settings_api
from stammbaum.api.files import OpenDialog, SaveDialog
from stammbaum.config import ICON_PATH, Settings, load_settings
from stammbaum.errors import DomainError, NotFoundError
from stammbaum.picks import PickStore
from stammbaum.security import (
    LOCAL_HOSTS,
    SESSION_COOKIE,
    SESSION_PATH,
    LocalOriginMiddleware,
    SessionMiddleware,
    SessionStore,
    is_valid_token,
    new_session_token,
)
from stammbaum.trees import TreeInfo
from stammbaum.workspace import TreeManager


class FrontendFiles(StaticFiles):
    """Gebaute Oberfläche mit passenden Cache-Regeln.

    index.html muss jedes Mal neu geprüft werden – sonst zeigt das Fenster nach einem
    Programm-Update die alte Oberfläche. Die Dateien unter assets/ tragen einen Hash im
    Namen (Vite), ändern sich also nie unter demselben Namen und dürfen dauerhaft im Cache
    bleiben.
    """

    async def get_response(self, path: str, scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == 200 and path.replace("\\", "/").startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(
    settings: Settings | None = None,
    save_dialog: SaveDialog | None = None,
    set_window_title: Callable[[str], None] | None = None,
    open_dialog: OpenDialog | None = None,
    session_token: str | None = None,
) -> FastAPI:
    """settings: Wurzel-Datenordner. save_dialog/open_dialog: native Dialoge, set_window_title:
    Fenstertitel setzen – beides nur im pywebview-Fenster (window.py). session_token: Geheimnis
    vorgeben (window.py braucht es schon beim Anlegen des Fensters), sonst ein neues."""
    settings = settings or load_settings()

    def on_open(tree: TreeInfo) -> None:
        if set_window_title is not None:
            set_window_title(f"{tree.name} – Ahnengrün")

    app = FastAPI(title="Ahnengrün")
    app.state.settings = settings
    # Bewusst KEIN app.state.engine mehr: alles läuft über den geöffneten Baum (api/deps.py).
    app.state.trees = TreeManager(settings, on_open=on_open)
    app.state.save_dialog = save_dialog
    app.state.open_dialog = open_dialog
    app.state.picks = PickStore()  # im Dialog gewählte Dateien (Plan 14)
    # Geheimnis dieses Serverstarts (Plan 15). Wer es kennt, holt sich über /api/session das
    # Sitzungs-Cookie; Start-Code (window.py, __main__.py) reicht es weiter.
    app.state.session_token = session_token or new_session_token()
    # Jede Anmeldung bekommt eine eigene Sitzungs-ID fürs Cookie – nicht das Geheimnis selbst.
    app.state.sessions = SessionStore()

    # Schutz gegen fremde Webseiten und Prozesse (siehe security.py). Die zuletzt hinzugefügte
    # Middleware läuft zuerst: erst Host prüfen (DNS-Rebinding), dann Origin (CSRF), zuletzt
    # die Sitzung.
    app.add_middleware(SessionMiddleware, sessions=app.state.sessions)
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

    @app.exception_handler(OverflowError)
    async def _too_large(_request: Request, _exc: OverflowError) -> JSONResponse:
        # SQLite kennt nur 64-Bit-Ganzzahlen; eine größere Id (Pfad oder Daten) bricht im
        # Datenbanktreiber ab, bevor etwas gespeichert ist – klare Meldung statt Fehler 500.
        return JSONResponse(
            status_code=422,
            content={"detail": {"code": "number_too_large", "message": "Eine Zahl ist zu groß."}},
        )

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(ICON_PATH, media_type="image/x-icon")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get(SESSION_PATH, include_in_schema=False)
    def session(token: str = "") -> Response:
        """Tauscht das Geheimnis gegen ein Sitzungs-Cookie und leitet auf die Oberfläche um –
        danach steht das Geheimnis nicht mehr in der Adresszeile."""
        if not is_valid_token(token, app.state.session_token):
            return JSONResponse(
                status_code=401,
                content={
                    "detail": {
                        "code": "invalid_session_token",
                        "message": "Ungültige Anmelde-Adresse – bitte Ahnengrün neu starten.",
                    }
                },
            )
        response = RedirectResponse("/", status_code=303)
        # Ohne max_age/expires: Das Cookie gilt nur, solange Fenster bzw. Browser offen sind.
        response.set_cookie(
            SESSION_COOKIE, app.state.sessions.create(), httponly=True, samesite="strict", path="/"
        )
        return response

    app.include_router(persons.router)
    app.include_router(photos.router)
    app.include_router(families.router)
    app.include_router(tree.router)
    app.include_router(files.router)
    app.include_router(settings_api.router)
    app.include_router(views.router)
    app.include_router(backups.router)
    app.include_router(trees.router)
    app.include_router(sources.router)
    app.include_router(places.router)
    app.include_router(research.router)
    app.include_router(reports.router)

    if settings.frontend_dir is not None and settings.frontend_dir.is_dir():
        # Zuletzt einbinden: /api/... hat Vorrang vor den statischen Dateien.
        app.mount("/", FrontendFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app

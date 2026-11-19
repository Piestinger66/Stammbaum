"""Schutz der lokalen API vor Zugriffen fremder Webseiten.

Die App hat keine Anmeldung und lauscht nur auf 127.0.0.1. Das allein reicht nicht:
Eine bösartige Webseite im Browser des Nutzers kann Anfragen an den lokalen Server
auslösen.

- DNS-Rebinding: Die fremde Domain wird auf 127.0.0.1 umgebogen; der Browser hält
  die Anfragen dann für "same origin". Abwehr: nur lokale Host-Header zulassen
  (TrustedHostMiddleware, siehe main.py).
- CSRF: Eine fremde Seite schickt z. B. per Formular einen POST. Abwehr: ändernde
  Anfragen mit fremdem Origin-Header ablehnen (diese Middleware).
- CSRF von einer anderen localhost-Adresse (Dev-Server, Jupyter … auf anderem Port –
  Security F2): Deren Origin ist „lokal“. Abwehr: Ändernde Anfragen müssen den Header
  X-Stammbaum: 1 tragen. Einen eigenen Header darf eine fremde Origin nur nach einem
  CORS-Preflight setzen, und den erlaubt dieser Server nie (keine CORS-Middleware).
- Andere lokale Prozesse, auch unter einem anderen Windows-Konto (Security F1/F7, Plan 15):
  Sie erreichen 127.0.0.1 direkt, ohne Browser. Abwehr: ein Geheimnis je Serverstart. Nur wer
  es kennt (das Programmfenster bzw. wer den Datenordner lesen darf), bekommt über
  /api/session ein Sitzungs-Cookie; jede andere /api-Anfrage ohne dieses Cookie → 401
  (SessionMiddleware).
- Cookies auf localhost sind nicht port-isoliert: Ein anderer lokaler Server bekommt das
  Cookie mitgeschickt. Darum steht im Cookie nicht das Geheimnis, sondern eine eigene
  zufällige Sitzungs-ID je Anmeldung (SessionStore). Mit ihr allein kann man keine weiteren
  Sitzungen anlegen, und sie gilt nur bis zum Programmende.
"""

import secrets
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

SESSION_COOKIE = "stammbaum_sitzung"
SESSION_PATH = "/api/session"
SESSION_FILE = "sitzung.url"
# Ohne Sitzung erreichbar: die Anmeldung selbst und der Lebenszeichen-Check (keine Daten).
OPEN_API_PATHS = {SESSION_PATH, "/api/health"}

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
APP_HEADER = "X-Stammbaum"


def is_local_origin(origin: str) -> bool:
    """True für http(s)://127.0.0.1 bzw. localhost mit beliebigem Port (z. B. Vite-Dev-Server)."""
    parts = urlsplit(origin)
    return parts.scheme in ("http", "https") and parts.hostname in LOCAL_HOSTS


def _forbidden(code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": {"code": code, "message": message}})


class LocalOriginMiddleware:
    """Lehnt ändernde Anfragen ab, deren Origin-Header nicht lokal ist oder denen der
    Header X-Stammbaum: 1 fehlt.

    Anfragen ganz ohne Origin-Header (curl, Tests, Same-Origin-GETs) bestehen die
    Origin-Prüfung – Browser setzen den Header bei fremden POST/PUT/DELETE-Anfragen immer.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin")
            response = None
            if origin is not None and not is_local_origin(origin.decode("latin-1")):
                response = _forbidden(
                    "foreign_origin", "Anfragen von fremden Webseiten sind nicht erlaubt."
                )
            elif headers.get(APP_HEADER.lower().encode()) != b"1":
                response = _forbidden(
                    "missing_app_header", "Ändernde Anfragen sind nur aus Ahnengrün erlaubt."
                )
            if response is not None:
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def is_valid_token(candidate: str | None, token: str) -> bool:
    """Vergleich in konstanter Zeit – die Antwortzeit verrät nichts über das Geheimnis."""
    return candidate is not None and secrets.compare_digest(
        candidate.encode("utf-8", "replace"), token.encode("utf-8")
    )


class SessionStore:
    """Sitzungs-IDs dieses Serverstarts – nur im Arbeitsspeicher, nach Programmende wertlos."""

    def __init__(self) -> None:
        self._ids: set[str] = set()

    def create(self) -> str:
        session_id = new_session_token()
        self._ids.add(session_id)
        return session_id

    def is_valid(self, candidate: str | None) -> bool:
        # Jede ID in konstanter Zeit vergleichen statt per Mengen-Nachschlagen (Hash-Vergleich
        # wäre zwar praktisch unbedenklich, so bleibt aber nichts zu erklären).
        if candidate is None:
            return False
        return any(is_valid_token(candidate, known) for known in tuple(self._ids))


def session_url(port: int, token: str) -> str:
    """Anmelde-Adresse: öffnet das Programmfenster beim Start bzw. steht in sitzung.url."""
    return f"http://127.0.0.1:{port}{SESSION_PATH}?token={token}"


def write_session_url(data_dir: Path, port: int, token: str) -> Path:
    """Anmelde-Adresse für Entwicklung/Vorschau ohne Programmfenster (Plan 15). Liegt im
    Datenordner, den nur das eigene Windows-Konto lesen kann – genau die Schutzgrenze."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / SESSION_FILE
    path.write_text(session_url(port, token) + "\n", encoding="utf-8")
    return path


def _session_cookie(headers: dict[bytes, bytes]) -> str | None:
    raw = headers.get(b"cookie")
    if raw is None:
        return None
    try:
        morsel = SimpleCookie(raw.decode("latin-1")).get(SESSION_COOKIE)
    except CookieError:
        return None
    return None if morsel is None else morsel.value


class SessionMiddleware:
    """Verlangt für /api-Anfragen das Sitzungs-Cookie (außer OPEN_API_PATHS). Das statische
    Frontend bleibt offen – es enthält keine Daten."""

    def __init__(self, app: ASGIApp, sessions: SessionStore) -> None:
        self.app = app
        self.sessions = sessions

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "") if scope["type"] == "http" else ""
        if (
            (path == "/api" or path.startswith("/api/"))
            and path not in OPEN_API_PATHS
            and not self.sessions.is_valid(_session_cookie(dict(scope["headers"])))
        ):
            response = JSONResponse(
                status_code=401,
                content={
                    "detail": {
                        "code": "no_session",
                        "message": "Keine gültige Sitzung – bitte Ahnengrün neu starten.",
                    }
                },
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)

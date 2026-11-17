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
"""

from urllib.parse import urlsplit

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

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
                    "missing_app_header", "Ändernde Anfragen sind nur aus Stammbaum erlaubt."
                )
            if response is not None:
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)

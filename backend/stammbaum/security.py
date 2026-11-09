"""Schutz der lokalen API vor Zugriffen fremder Webseiten.

Die App hat keine Anmeldung und lauscht nur auf 127.0.0.1. Das allein reicht nicht:
Eine bösartige Webseite im Browser des Nutzers kann Anfragen an den lokalen Server
auslösen.

- DNS-Rebinding: Die fremde Domain wird auf 127.0.0.1 umgebogen; der Browser hält
  die Anfragen dann für "same origin". Abwehr: nur lokale Host-Header zulassen
  (TrustedHostMiddleware, siehe main.py).
- CSRF: Eine fremde Seite schickt z. B. per Formular einen POST. Abwehr: ändernde
  Anfragen mit fremdem Origin-Header ablehnen (diese Middleware).
"""

from urllib.parse import urlsplit

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def is_local_origin(origin: str) -> bool:
    """True für http(s)://127.0.0.1 bzw. localhost mit beliebigem Port (z. B. Vite-Dev-Server)."""
    parts = urlsplit(origin)
    return parts.scheme in ("http", "https") and parts.hostname in LOCAL_HOSTS


class LocalOriginMiddleware:
    """Lehnt ändernde Anfragen ab, deren Origin-Header nicht lokal ist.

    Anfragen ganz ohne Origin-Header (curl, Tests, Same-Origin-GETs) bleiben erlaubt –
    Browser setzen den Header bei fremden POST/PUT/DELETE-Anfragen immer.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin")
            if origin is not None and not is_local_origin(origin.decode("latin-1")):
                response = JSONResponse(
                    status_code=403,
                    content={
                        "detail": {
                            "code": "foreign_origin",
                            "message": "Anfragen von fremden Webseiten sind nicht erlaubt.",
                        }
                    },
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)

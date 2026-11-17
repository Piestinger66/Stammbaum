"""Start: uv run python -m stammbaum"""

import sys

import uvicorn

from stammbaum.config import HOST, PORT, load_settings
from stammbaum.instance import ALREADY_RUNNING_MESSAGE, AlreadyRunning, single_instance
from stammbaum.main import create_app
from stammbaum.security import write_session_url


def main() -> None:
    # Auch der Browserbetrieb zählt: Server und Programmfenster teilen sich die Datenbank.
    settings = load_settings()
    try:
        with single_instance(settings.data_dir):
            app = create_app(settings)
            # Browserbetrieb hat kein Fenster, das sich anmeldet: Anmelde-Adresse in den
            # Datenordner schreiben (Plan 15) – einmal im Browser öffnen, dann geht alles.
            url_file = write_session_url(settings.data_dir, PORT, app.state.session_token)
            print(f"Anmelde-Adresse steht in {url_file}", flush=True)
            try:
                uvicorn.run(app, host=HOST, port=PORT)
            finally:
                # Kein veraltetes Geheimnis liegen lassen. Schutz der Datei selbst: Der
                # Datenordner liegt im Benutzerprofil (ACL nur eigenes Konto, SYSTEM, Admins).
                url_file.unlink(missing_ok=True)
    except AlreadyRunning:
        sys.exit(ALREADY_RUNNING_MESSAGE)


if __name__ == "__main__":
    main()

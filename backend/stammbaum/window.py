"""Natives Programmfenster (pywebview, Option D aus docs/design.md).

Start: uv run --extra fenster stammbaum-fenster

Der Server läuft wie im Browserbetrieb auf 127.0.0.1 – nur auf einem freien Port und in
einem Hintergrund-Thread; das Fenster zeigt die gewohnte Oberfläche. Das Frontend spricht
weiterhin nur per HTTP mit dem Backend (keine js_api-Brücke). Einzige Ergänzung: ein
nativer „Speichern unter“-Dialog für Sicherung und Export (POST /api/files/save).

Programmsymbol: Das Fenster läuft unter pythonw.exe; ohne eigene App-ID würde Windows es in der
Taskleiste unter „Python“ einsortieren und dessen Symbol zeigen. Daher eigene App-ID + Symbol
am Fenster (pywebview setzt `icon` unter WinForms tatsächlich, obwohl die Doku nur GTK/QT nennt).
"""

import ctypes
import socket
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

import uvicorn

from stammbaum.config import HOST, ICON_PATH, load_settings
from stammbaum.instance import ALREADY_RUNNING_MESSAGE, AlreadyRunning, single_instance
from stammbaum.main import create_app
from stammbaum.security import new_session_token, session_url


def free_port() -> int:
    """Vom Betriebssystem einen freien Port geben lassen (Port 0 = beliebig)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def _run_in_sta_thread(task):
    """Führt task in einem eigenen .NET-Thread im STA-Modus aus und liefert sein Ergebnis.

    Hintergrund (Spike 2026-11-11): pywebview ruft unter Windows den WinForms-Dialog im
    aufrufenden Thread auf. Die Worker-Threads des Servers laufen im MTA-Modus – dort
    scheitert der Dialog, und pywebview meldet das still als „abgebrochen“. WinForms-Dialoge
    brauchen einen STA-Thread.
    """
    from System.Threading import ApartmentState, Thread, ThreadStart

    result = {}
    errors = []

    def body():
        try:
            result["value"] = task()
        except Exception as exc:  # im .NET-Thread fangen, im Aufrufer erneut auslösen
            errors.append(exc)

    thread = Thread(ThreadStart(body))
    thread.SetApartmentState(ApartmentState.STA)
    thread.Start()
    thread.Join()
    if errors:
        raise errors[0]
    return result.get("value")


def make_save_dialog(window):
    """Speichern-Dialog für create_app: Vorschlag rein, gewählter Pfad (oder None) raus."""
    import webview

    def save_dialog(suggested_name: str) -> Path | None:
        def ask() -> object:
            return window.create_file_dialog(webview.FileDialog.SAVE, save_filename=suggested_name)

        chosen = _run_in_sta_thread(ask) if sys.platform == "win32" else ask()
        # pywebview liefert je nach Plattform einen String oder ein Tupel mit einem Pfad.
        if isinstance(chosen, (list, tuple)):
            chosen = chosen[0] if chosen else None
        return Path(chosen) if chosen else None

    return save_dialog


def make_open_dialog(window):
    """Öffnen-Dialog für create_app (Wunschliste 7): Startordner und Dateitypen rein, gewählte
    Datei (oder None) raus."""
    import webview

    def open_dialog(start_dir: Path, file_types: tuple[str, ...]) -> Path | None:
        def ask() -> object:
            return window.create_file_dialog(
                webview.FileDialog.OPEN,
                directory=str(start_dir),
                file_types=file_types,
            )

        chosen = _run_in_sta_thread(ask) if sys.platform == "win32" else ask()
        if isinstance(chosen, (list, tuple)):
            chosen = chosen[0] if chosen else None
        return Path(chosen) if chosen else None

    return open_dialog


def main() -> None:
    """Befehl stammbaum-fenster: mit Schutz gegen doppelten Start."""
    try:
        with single_instance(load_settings().data_dir):
            run_window()
    except AlreadyRunning:
        sys.exit(ALREADY_RUNNING_MESSAGE)


APP_USER_MODEL_ID = "Stammbaum.Programm"


def set_app_user_model_id(shell32) -> bool:
    """Eigene Taskleisten-Identität setzen; muss vor dem ersten Fenster passieren.

    `shell32` ist ctypes.windll.shell32 (oder ein Ersatz im Test), None außerhalb von Windows.
    Scheitert der Aufruf, öffnet das Fenster trotzdem – nur mit Python-Gruppierung.
    """
    if shell32 is None:
        return False
    return shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID) == 0


def _windows_shell32():
    return ctypes.windll.shell32 if sys.platform == "win32" else None


def title_setter(window) -> Callable[[str], None]:
    """Fenstertitel setzen, ohne zu blockieren: pywebview wartet beim Setzen, bis das Fenster
    geladen ist – der erste Aufruf kommt aber schon aus create_app, VOR webview.start."""

    def set_title(title: str) -> None:
        threading.Thread(target=setattr, args=(window, "title", title), daemon=True).start()

    return set_title


def run_window() -> None:
    """Server + Fenster; blockiert, bis das Fenster geschlossen wird. Die Sperre gegen
    doppelten Start muss der Aufrufer halten (main bzw. launcher.main)."""
    try:
        import webview
    except ImportError:
        sys.exit("pywebview fehlt. Start mit: uv run --extra fenster stammbaum-fenster")

    port = free_port()
    # Sitzungsgeheimnis (Plan 15): Das Fenster öffnet die Anmelde-Adresse, bekommt dort das
    # Cookie und wird auf die Oberfläche umgeleitet. Nur dieses Fenster kennt das Geheimnis.
    token = new_session_token()
    window = webview.create_window(
        "Stammbaum", session_url(port, token), width=1400, height=900, min_size=(800, 500)
    )
    app = create_app(
        save_dialog=make_save_dialog(window),
        open_dialog=make_open_dialog(window),
        set_window_title=title_setter(window),
        session_token=token,
    )
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    # Erst das Fenster öffnen, wenn der Server Anfragen annimmt.
    while not server.started:
        if not thread.is_alive():
            sys.exit("Server konnte nicht starten.")
        time.sleep(0.05)

    set_app_user_model_id(_windows_shell32())
    webview.start(icon=str(ICON_PATH))  # blockiert, bis das Fenster geschlossen wird
    server.should_exit = True
    thread.join(timeout=5)


if __name__ == "__main__":
    main()

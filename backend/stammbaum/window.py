"""Natives Programmfenster (pywebview, Option D aus docs/design.md).

Start: uv run stammbaum-fenster (Standardstart; der Browserbetrieb `python -m stammbaum` bleibt
für die Entwicklung)

Der Server läuft wie im Browserbetrieb auf 127.0.0.1 – nur auf einem freien Port und in
einem Hintergrund-Thread; das Fenster zeigt die gewohnte Oberfläche. Das Frontend spricht
weiterhin nur per HTTP mit dem Backend (keine js_api-Brücke). Einzige Ergänzung: ein
nativer „Speichern unter“-Dialog für Sicherung und Export (POST /api/files/save).

Programmsymbol: Das Fenster läuft unter pythonw.exe; ohne eigene App-ID würde Windows es in der
Taskleiste unter „Python“ einsortieren und dessen Symbol zeigen. Daher eigene App-ID + Symbol
am Fenster (pywebview setzt `icon` unter WinForms tatsächlich, obwohl die Doku nur GTK/QT nennt).
"""

import ctypes
import os
import socket
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

import uvicorn

from stammbaum.config import HOST, ICON_PATH, load_settings
from stammbaum.instance import (
    ALREADY_RUNNING_MESSAGE,
    AlreadyRunning,
    running_pid,
    single_instance,
)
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
        pid = running_pid(load_settings().data_dir)
        if pid is None or not bring_process_to_front(pid):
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


# --- Fenster nach vorne holen --------------------------------------------------------
# Windows lässt ein neues Fenster nur nach vorne, wenn sein Programm dazu berechtigt ist
# („Vordergrund-Sperre“). Beim Doppelklick aufs Desktop-Symbol startet erst uvw, dann Python;
# dauert der Start länger (Datenbank-Update, Sicherung) oder klickt man inzwischen woanders
# hin, verfällt die Berechtigung – das Fenster blinkt dann nur in der Taskleiste.

SW_RESTORE = 9
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
_SWP_NOSIZE_NOMOVE_SHOW = 0x0001 | 0x0002 | 0x0040


def bring_to_front(user32, hwnd: int) -> bool:
    """Fenster sichtbar nach vorne holen; True, wenn es danach im Vordergrund ist.

    `user32` ist ctypes.windll.user32 (oder ein Ersatz im Test), None außerhalb von Windows.
    Trick: kurz an die Eingabe des bisherigen Vordergrund-Fensters anhängen – dann erlaubt
    Windows SetForegroundWindow. Klappt es trotzdem nicht, wenigstens kurz „immer oben“,
    damit das Fenster nicht hinter anderen versteckt bleibt.
    """
    if user32 is None or not hwnd:
        return False
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    foreground = user32.GetForegroundWindow()
    if foreground == hwnd:
        return True
    other = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    own = user32.GetWindowThreadProcessId(hwnd, None)
    attached = bool(other and own and other != own and user32.AttachThreadInput(other, own, True))
    try:
        user32.BringWindowToTop(hwnd)
        in_front = bool(user32.SetForegroundWindow(hwnd))
    finally:
        if attached:
            user32.AttachThreadInput(other, own, False)
    if not in_front:
        for after in (HWND_TOPMOST, HWND_NOTOPMOST):
            user32.SetWindowPos(hwnd, after, 0, 0, 0, 0, _SWP_NOSIZE_NOMOVE_SHOW)
    return in_front


def _windows_user32():
    """user32 mit Typangaben (Fenster-Handles sind unter 64 Bit Zeiger, kein int)."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    hwnd, dword, boolean = wintypes.HWND, wintypes.DWORD, wintypes.BOOL
    signatures = {
        "IsIconic": ([hwnd], boolean),
        "ShowWindow": ([hwnd, ctypes.c_int], boolean),
        "GetForegroundWindow": ([], hwnd),
        "GetWindowThreadProcessId": ([hwnd, ctypes.POINTER(dword)], dword),
        "AttachThreadInput": ([dword, dword, boolean], boolean),
        "BringWindowToTop": ([hwnd], boolean),
        "SetForegroundWindow": ([hwnd], boolean),
        "SetWindowPos": (
            [hwnd, hwnd, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT],
            boolean,
        ),
        "IsWindowVisible": ([hwnd], boolean),
    }
    for name, (args, result) in signatures.items():
        function = getattr(user32, name)
        function.argtypes, function.restype = args, result
    return user32


def _own_window(user32) -> int:
    """Sichtbares Hauptfenster dieses Prozesses (pywebview verrät das Handle nicht threadsicher)."""
    return _window_of_process(user32, os.getpid())


def _window_of_process(user32, pid: int) -> int:
    """Erstes sichtbares Fenster des Prozesses; 0, wenn er (noch) keines hat."""
    from ctypes import wintypes

    pid = ctypes.c_ulong(pid).value
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _lparam):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else 0


def bring_process_to_front(pid: int) -> bool:
    """Fenster einer anderen (laufenden) Instanz nach vorne holen; False, wenn es keins gibt
    (z. B. Browserbetrieb oder das Fenster öffnet sich gerade erst)."""
    user32 = _windows_user32()
    if user32 is None:
        return False
    hwnd = _window_of_process(user32, pid)
    if not hwnd:
        return False
    bring_to_front(user32, hwnd)  # klappt der Fokus nicht, liegt es wenigstens kurz oben
    return True


def front_when_shown(window) -> None:
    """Läuft in eigenem Thread (webview.start(func)): wartet aufs Fenster, holt es nach vorne."""
    if not window.events.shown.wait(30):
        return
    user32 = _windows_user32()
    if user32 is not None:
        bring_to_front(user32, _own_window(user32))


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
        sys.exit("pywebview fehlt. Bitte im Ordner backend „uv sync“ ausführen.")

    port = free_port()
    # Sitzungsgeheimnis (Plan 15): Das Fenster öffnet die Anmelde-Adresse, bekommt dort das
    # Cookie und wird auf die Oberfläche umgeleitet. Nur dieses Fenster kennt das Geheimnis.
    token = new_session_token()
    window = webview.create_window(
        "Ahnengrün", session_url(port, token), width=1400, height=900, min_size=(800, 500)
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
    # blockiert, bis das Fenster geschlossen wird; front_when_shown läuft daneben im Thread
    webview.start(front_when_shown, (window,), icon=str(ICON_PATH))
    server.should_exit = True
    thread.join(timeout=5)


if __name__ == "__main__":
    main()

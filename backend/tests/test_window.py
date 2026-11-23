"""Programmfenster: eigene Identität in der Taskleiste (ohne echtes Fenster testbar)."""

from stammbaum.window import APP_USER_MODEL_ID, set_app_user_model_id


class FakeShell32:
    def __init__(self, result=0):
        self.result = result
        self.calls: list[str] = []

    def SetCurrentProcessExplicitAppUserModelID(self, app_id):  # noqa: N802 (Windows-API-Name)
        self.calls.append(app_id)
        return self.result


def test_sets_own_app_id_so_taskbar_does_not_group_under_python():
    shell32 = FakeShell32()
    assert set_app_user_model_id(shell32) is True
    assert shell32.calls == [APP_USER_MODEL_ID]


def test_failure_is_not_fatal():
    # HRESULT != 0: Fenster öffnet trotzdem, nur mit Python-Gruppierung.
    assert set_app_user_model_id(FakeShell32(result=-2147024809)) is False


def test_without_windows_nothing_happens():
    assert set_app_user_model_id(None) is False


def test_title_setter_does_not_block():
    """pywebview wartet beim Setzen des Titels, bis das Fenster geladen ist. Der erste Aufruf
    kommt aus create_app VOR webview.start – er darf den Start nicht aufhalten."""
    import threading

    from stammbaum.window import title_setter

    loaded = threading.Event()
    done = threading.Event()

    class FakeWindow:
        @property
        def title(self):
            return self._title

        @title.setter
        def title(self, value):
            loaded.wait(5)  # wie pywebview: blockiert bis "geladen"
            self._title = value
            done.set()

    window = FakeWindow()
    title_setter(window)("Testfamilie – Ahnengrün")  # kehrt sofort zurück
    assert not done.is_set()
    loaded.set()
    assert done.wait(5)
    assert window.title == "Testfamilie – Ahnengrün"


# --- Fenster nach vorne holen --------------------------------------------------------


class FakeUser32:
    """Merkt sich die Aufrufe; Vordergrund-Sperre per `allow_foreground` nachstellbar."""

    def __init__(self, *, foreground=99, minimized=False, allow_foreground=True):
        self.foreground = foreground
        self.minimized = minimized
        self.allow_foreground = allow_foreground
        self.calls: list[tuple] = []

    def IsIconic(self, hwnd):  # noqa: N802
        return self.minimized

    def ShowWindow(self, hwnd, cmd):  # noqa: N802
        self.calls.append(("ShowWindow", hwnd, cmd))
        self.minimized = False
        return 1

    def GetForegroundWindow(self):  # noqa: N802
        return self.foreground

    def GetWindowThreadProcessId(self, hwnd, _pid):  # noqa: N802
        return {99: 7, 42: 3}.get(hwnd, 0)

    def AttachThreadInput(self, a, b, attach):  # noqa: N802
        self.calls.append(("AttachThreadInput", a, b, attach))
        return 1

    def BringWindowToTop(self, hwnd):  # noqa: N802
        self.calls.append(("BringWindowToTop", hwnd))
        return 1

    def SetForegroundWindow(self, hwnd):  # noqa: N802
        self.calls.append(("SetForegroundWindow", hwnd))
        if self.allow_foreground:
            self.foreground = hwnd
        return int(self.allow_foreground)

    def SetWindowPos(self, hwnd, after, *_rest):  # noqa: N802
        self.calls.append(("SetWindowPos", hwnd, after))
        return 1


def _names(user32):
    return [c[0] for c in user32.calls]


def test_bring_to_front_borrows_input_of_foreground_window():
    from stammbaum.window import bring_to_front

    user32 = FakeUser32()
    assert bring_to_front(user32, 42) is True
    assert user32.foreground == 42
    # an die Eingabe des bisherigen Vordergrund-Fensters anhängen und wieder lösen
    assert user32.calls[0] == ("AttachThreadInput", 7, 3, True)
    assert user32.calls[-1] == ("AttachThreadInput", 7, 3, False)
    assert "SetWindowPos" not in _names(user32)


def test_minimized_window_is_restored_first():
    from stammbaum.window import SW_RESTORE, bring_to_front

    user32 = FakeUser32(minimized=True)
    bring_to_front(user32, 42)
    assert user32.calls[0] == ("ShowWindow", 42, SW_RESTORE)


def test_when_windows_refuses_window_is_at_least_shown_on_top():
    """Vordergrund-Sperre: dann wenigstens kurz „immer oben“, damit es sichtbar wird."""
    from stammbaum.window import HWND_NOTOPMOST, HWND_TOPMOST, bring_to_front

    user32 = FakeUser32(allow_foreground=False)
    assert bring_to_front(user32, 42) is False
    positions = [c for c in user32.calls if c[0] == "SetWindowPos"]
    assert positions == [("SetWindowPos", 42, HWND_TOPMOST), ("SetWindowPos", 42, HWND_NOTOPMOST)]


def test_already_in_front_does_nothing():
    from stammbaum.window import bring_to_front

    user32 = FakeUser32(foreground=42)
    assert bring_to_front(user32, 42) is True
    assert user32.calls == []


def test_bring_to_front_without_windows_or_handle():
    from stammbaum.window import bring_to_front

    assert bring_to_front(None, 42) is False
    assert bring_to_front(FakeUser32(), 0) is False

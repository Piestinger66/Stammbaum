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

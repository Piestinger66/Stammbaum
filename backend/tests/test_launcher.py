"""Doppelklick-Start: Frontend nur bei Bedarf installieren/bauen, Fehler sichtbar machen."""

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from stammbaum import launcher
from stammbaum.launcher import LauncherError


def touch(path: Path, mtime: float) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")
    os.utime(path, (mtime, mtime))
    return path


@pytest.fixture
def frontend(tmp_path):
    """Frontend-Ordner, in dem alles aktuell ist: Quellen 100, node_modules 200, dist 300."""
    root = tmp_path / "frontend"
    touch(root / "package.json", 100)
    touch(root / "package-lock.json", 100)
    touch(root / "index.html", 100)
    touch(root / "src" / "lib" / "tree" / "edges.ts", 100)
    touch(root / "node_modules" / ".package-lock.json", 200)
    touch(root / "dist" / "index.html", 300)
    return root


# --- Was ist zu tun? -----------------------------------------------------------------


def test_up_to_date_needs_nothing(frontend):
    assert not launcher.needs_install(frontend)
    assert not launcher.needs_build(frontend)


def test_missing_node_modules_needs_install(frontend):
    (frontend / "node_modules" / ".package-lock.json").unlink()
    assert launcher.needs_install(frontend)


def test_newer_lockfile_needs_install(frontend):
    touch(frontend / "package-lock.json", 250)
    assert launcher.needs_install(frontend)


def test_missing_dist_needs_build(frontend):
    (frontend / "dist" / "index.html").unlink()
    assert launcher.needs_build(frontend)


def test_changed_source_deep_in_src_needs_build(frontend):
    touch(frontend / "src" / "lib" / "tree" / "edges.ts", 400)
    assert launcher.needs_build(frontend)


def test_new_config_file_needs_build(frontend):
    touch(frontend / "vite.config.ts", 400)
    assert launcher.needs_build(frontend)


# --- Vorbereiten ---------------------------------------------------------------------


def test_prepare_runs_nothing_when_up_to_date(frontend):
    calls = []
    launcher.prepare_frontend(frontend, calls.append, npm=None)  # ohne npm kein Fehler
    assert calls == []


def test_prepare_installs_and_builds_in_order(frontend):
    touch(frontend / "package-lock.json", 400)  # neue Abhängigkeiten → auch neu bauen
    calls = []
    launcher.prepare_frontend(frontend, calls.append, npm="npm")
    assert calls == [["npm", "ci"], ["npm", "run", "build"]]


def test_prepare_only_builds_when_sources_changed(frontend):
    touch(frontend / "src" / "App.svelte", 400)
    calls = []
    launcher.prepare_frontend(frontend, calls.append, npm="npm")
    assert calls == [["npm", "run", "build"]]


def test_prepare_without_npm_explains_what_is_missing(frontend):
    (frontend / "dist" / "index.html").unlink()
    with pytest.raises(LauncherError, match="Node.js"):
        launcher.prepare_frontend(frontend, lambda args: None, npm=None)


# --- Befehle ausführen ---------------------------------------------------------------


def test_run_logged_writes_output_to_log(tmp_path):
    log = io.StringIO()
    launcher.run_logged([sys.executable, "-c", "print('gebaut')"], log, tmp_path)
    assert "gebaut" in log.getvalue()


def test_run_logged_failure_names_log_file(tmp_path):
    log_path = tmp_path / "start.log"
    with open(log_path, "w", encoding="utf-8") as log:
        with pytest.raises(LauncherError, match="start.log"):
            launcher.run_logged(
                [sys.executable, "-c", "import sys; print('kaputt'); sys.exit(3)"], log, tmp_path
            )
    assert "kaputt" in log_path.read_text(encoding="utf-8")


def test_run_logged_missing_program(tmp_path):
    with pytest.raises(LauncherError, match="nicht gefunden"):
        launcher.run_logged([str(tmp_path / "gibtsnicht.exe")], io.StringIO(), tmp_path)


# --- Start insgesamt -----------------------------------------------------------------


@pytest.fixture
def start_env(tmp_path, monkeypatch, frontend):
    """main() mit Testordnern; Fehlermeldungen werden gesammelt statt angezeigt."""
    monkeypatch.setenv("STAMMBAUM_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(launcher, "FRONTEND_DIR", frontend)
    shown = []
    monkeypatch.setattr(launcher, "show_error", shown.append)
    return shown


def test_main_opens_window_when_ready(start_env, monkeypatch):
    opened = []
    monkeypatch.setattr(launcher, "open_window", lambda: opened.append(True))
    launcher.main()
    assert opened == [True]
    assert start_env == []


def test_main_shows_error_instead_of_crashing(start_env, monkeypatch, tmp_path):
    def broken():
        raise RuntimeError("Fenster kaputt")

    monkeypatch.setattr(launcher, "open_window", broken)
    launcher.main()
    assert len(start_env) == 1
    assert "start.log" in start_env[0]
    assert "Fenster kaputt" in (tmp_path / "data" / "logs" / "start.log").read_text("utf-8")


def test_main_shows_exit_message(start_env, monkeypatch):
    def exits():
        sys.exit("Server konnte nicht starten.")

    monkeypatch.setattr(launcher, "open_window", exits)
    launcher.main()
    assert start_env == ["Server konnte nicht starten."]


def test_main_refuses_second_start_and_keeps_log(start_env, monkeypatch, tmp_path):
    from stammbaum.instance import single_instance

    log_path = tmp_path / "data" / "logs" / "start.log"
    touch(log_path, 1).write_text("Protokoll der laufenden Instanz", encoding="utf-8")
    infos, opened = [], []
    monkeypatch.setattr(launcher, "show_info", infos.append)
    monkeypatch.setattr(launcher, "open_window", lambda: opened.append(True))
    monkeypatch.setattr(launcher, "bring_running_to_front", lambda _pid: False)

    with single_instance(tmp_path / "data"):  # erste Instanz läuft
        launcher.main()

    assert opened == []
    assert len(infos) == 1 and "bereits" in infos[0]
    assert log_path.read_text(encoding="utf-8") == "Protokoll der laufenden Instanz"


def test_second_start_brings_running_window_to_front(start_env, monkeypatch, tmp_path):
    """Statt eines Hinweises, der hinter anderen Fenstern verschwinden kann, kommt das
    laufende Programmfenster nach vorne."""
    import os

    from stammbaum.instance import single_instance

    infos, fronted = [], []
    monkeypatch.setattr(launcher, "show_info", infos.append)
    monkeypatch.setattr(launcher, "open_window", lambda: None)
    monkeypatch.setattr(launcher, "bring_running_to_front", lambda pid: fronted.append(pid) or True)

    with single_instance(tmp_path / "data"):
        launcher.main()

    assert fronted == [os.getpid()]
    assert infos == []


def test_message_boxes_stay_on_top():
    """Ohne Konsole verliert der Start das Recht, sich nach vorne zu holen – das
    Meldungsfenster muss deshalb „immer oben“ sein, sonst bleibt es unbemerkt hinten."""
    MB_SETFOREGROUND, MB_TOPMOST = 0x10000, 0x40000
    for icon in (launcher.MB_ICONERROR, launcher.MB_ICONINFORMATION):
        flags = launcher.message_box_flags(icon)
        assert flags & MB_TOPMOST and flags & MB_SETFOREGROUND and flags & icon


# --- Verknüpfung ---------------------------------------------------------------------


def test_shortcut_arguments_point_to_backend(tmp_path):
    args = launcher.shortcut_arguments(tmp_path / "mit Leerzeichen" / "backend")
    assert args == (f'run --project "{tmp_path / "mit Leerzeichen" / "backend"}" stammbaum-start')


def test_uvw_is_found_next_to_uv(tmp_path):
    uv = touch(tmp_path / "uv.exe", 1)
    uvw = touch(tmp_path / "uvw.exe", 1)
    assert launcher.find_uvw({"UV": str(uv)}) == uvw


def test_uvw_missing_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher.shutil, "which", lambda name: None)
    with pytest.raises(LauncherError, match="uvw"):
        launcher.find_uvw({"UV": str(tmp_path / "uv.exe")})


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell 5.1 gibt es nur unter Windows")
def test_powershell_output_keeps_umlauts():
    # Windows PowerShell schreibt sonst in der Konsolen-Codepage; das „ü“ in
    # „Ahnengrün.lnk“ ließ sich nicht dekodieren und stdout blieb None.
    result = launcher.run_powershell("Write-Output 'Ahnengrün'", dict(os.environ))
    assert result.returncode == 0
    assert result.stdout.strip() == "Ahnengrün"


def test_create_shortcut_reports_path_with_umlaut(tmp_path, monkeypatch, capsys):
    calls = []

    def fake_run_powershell(script, env):
        calls.append((script, env))
        return subprocess.CompletedProcess(
            [], 0, stdout="C:\\Desktop\\Ahnengrün.lnk\r\n", stderr=""
        )

    monkeypatch.setattr(launcher.sys, "platform", "win32")
    monkeypatch.setattr(launcher, "find_uvw", lambda environ: tmp_path / "uvw.exe")
    monkeypatch.setattr(launcher, "run_powershell", fake_run_powershell)
    launcher.create_shortcut()
    assert capsys.readouterr().out.strip() == "Verknüpfung angelegt: C:\\Desktop\\Ahnengrün.lnk"
    script, env = calls[0]
    assert "Ahnengrün.lnk" in script
    assert env["SB_TARGET"] == str(tmp_path / "uvw.exe")

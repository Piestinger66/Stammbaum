"""Schutz gegen doppelten Start: höchstens ein Programm je Datenordner."""

import pytest

from stammbaum.instance import AlreadyRunning, single_instance


def test_second_start_is_refused(tmp_path):
    with single_instance(tmp_path):
        with pytest.raises(AlreadyRunning):
            with single_instance(tmp_path):
                pass


def test_lock_is_released_after_end(tmp_path):
    with single_instance(tmp_path):
        pass
    with single_instance(tmp_path):  # darf wieder starten
        pass


def test_lock_is_released_after_error(tmp_path):
    with pytest.raises(RuntimeError):
        with single_instance(tmp_path):
            raise RuntimeError("Absturz")
    with single_instance(tmp_path):
        pass


def test_other_data_dir_is_independent(tmp_path):
    with single_instance(tmp_path / "a"):
        with single_instance(tmp_path / "b"):  # legt den Ordner bei Bedarf an
            pass


def test_running_instance_leaves_its_process_id(tmp_path):
    """Ein zweiter Start soll das Fenster der laufenden Instanz nach vorne holen –
    dafür muss er wissen, welcher Prozess sie ist."""
    import os

    from stammbaum.instance import running_pid

    with single_instance(tmp_path):
        assert running_pid(tmp_path) == os.getpid()
    assert running_pid(tmp_path) is None  # nach dem Ende aufgeräumt


def test_running_pid_tolerates_missing_or_broken_file(tmp_path):
    from stammbaum.instance import PID_NAME, running_pid

    assert running_pid(tmp_path) is None
    (tmp_path / PID_NAME).write_text("kaputt", encoding="utf-8")
    assert running_pid(tmp_path) is None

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

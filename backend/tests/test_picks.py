"""Einmal-Kennungen für im Dialog gewählte Dateien (Plan 14, Schritt 4)."""

from pathlib import Path

from stammbaum.picks import PickStore


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_token_gives_path_once():
    store = PickStore()
    token = store.put(Path("C:/ahnen/familie.ged"))
    assert len(token) >= 20  # zufällig und nicht zu erraten
    assert store.take(token) == Path("C:/ahnen/familie.ged")
    assert store.take(token) is None  # einmal nutzbar


def test_unknown_token():
    assert PickStore().take("erfunden") is None


def test_tokens_differ():
    store = PickStore()
    assert store.put(Path("a.ged")) != store.put(Path("a.ged"))


def test_token_expires():
    clock = Clock()
    store = PickStore(ttl=600, clock=clock)
    token = store.put(Path("a.ged"))
    clock.now += 601
    assert store.take(token) is None


def test_oldest_token_drops_out():
    store = PickStore(max_entries=2)
    first = store.put(Path("1.ged"))
    second = store.put(Path("2.ged"))
    third = store.put(Path("3.ged"))
    assert store.take(first) is None
    assert store.take(second) == Path("2.ged")
    assert store.take(third) == Path("3.ged")

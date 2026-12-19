"""Tests for the MemoryManager."""

from __future__ import annotations

from core.memory import MemoryManager


class TestMemoryManager:
    def test_initial_empty(self) -> None:
        mm = MemoryManager()
        assert mm.keys() == []

    def test_initial_with_data(self) -> None:
        mm = MemoryManager(initial={"key": "value"})
        assert mm.get("key") == "value"

    def test_set_and_get(self) -> None:
        mm = MemoryManager()
        mm.set("name", "test")
        assert mm.get("name") == "test"

    def test_get_default(self) -> None:
        mm = MemoryManager()
        assert mm.get("missing", "fallback") == "fallback"

    def test_get_none_default(self) -> None:
        mm = MemoryManager()
        assert mm.get("missing") is None

    def test_delete_existing(self) -> None:
        mm = MemoryManager(initial={"a": 1, "b": 2})
        mm.delete("a")
        assert mm.keys() == ["b"]

    def test_delete_missing(self) -> None:
        mm = MemoryManager(initial={"a": 1})
        mm.delete("nonexistent")  # should not raise
        assert mm.keys() == ["a"]

    def test_clear(self) -> None:
        mm = MemoryManager(initial={"a": 1, "b": 2})
        mm.clear()
        assert mm.keys() == []

    def test_contains(self) -> None:
        mm = MemoryManager(initial={"present": "yes"})
        assert mm.contains("present") is True
        assert mm.contains("absent") is False

    def test_keys(self) -> None:
        mm = MemoryManager(initial={"z": 3, "y": 2, "x": 1})
        assert mm.keys() == ["z", "y", "x"]

    def test_to_dict(self) -> None:
        mm = MemoryManager(initial={"a": 1, "b": 2})
        d = mm.to_dict()
        assert d == {"a": 1, "b": 2}
        d["a"] = 99  # mutation should not affect original
        assert mm.get("a") == 1

    def test_overwrite(self) -> None:
        mm = MemoryManager(initial={"key": "old"})
        mm.set("key", "new")
        assert mm.get("key") == "new"

"""Tests for the ArtifactManager."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from core.artifact_manager import ArtifactManager


class TestArtifactManager:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self.mgr = ArtifactManager(self._tmp)

    def test_save_and_load(self) -> None:
        self.mgr.save("test/hello.md", "Hello, world!")
        content = self.mgr.load("test/hello.md")
        assert content == "Hello, world!"

    def test_save_creates_directories(self) -> None:
        path = self.mgr.save("a/b/c/deep.md", "deep")
        assert path.exists()
        assert path.parent.name == "c"

    def test_exists(self) -> None:
        assert self.mgr.exists("missing.md") is False
        self.mgr.save("present.md", "content")
        assert self.mgr.exists("present.md") is True

    def test_list_files_empty(self) -> None:
        assert self.mgr.list_files() == []

    def test_list_files(self) -> None:
        self.mgr.save("f1.md", "one")
        self.mgr.save("sub/f2.md", "two")
        files = self.mgr.list_files()
        assert len(files) == 2

    def test_overwrite(self) -> None:
        self.mgr.save("same.md", "original")
        self.mgr.save("same.md", "overwritten")
        assert self.mgr.load("same.md") == "overwritten"

    def test_directory_traversal_blocked(self) -> None:
        with pytest.raises(ValueError):
            self.mgr.save("../escape.md", "bad")

    def test_empty_path_raises(self) -> None:
        with pytest.raises(ValueError):
            self.mgr.save("", "content")

    def test_root_property(self) -> None:
        assert self.mgr.root == self._tmp.resolve()

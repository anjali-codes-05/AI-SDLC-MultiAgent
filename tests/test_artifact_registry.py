"""Tests for the ArtifactRegistry."""

from __future__ import annotations

import tempfile
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry


class TestArtifactRegistry:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self._manager = ArtifactManager(self._tmp)
        self._registry = ArtifactRegistry(self._manager)

    def test_refresh_empty(self) -> None:
        self._registry.refresh()
        assert self._registry.entries == {}

    def test_refresh_with_files(self) -> None:
        self._manager.save("01_planning/exec_plan.md", "plan")
        self._manager.save("04_engineering/generated/app.py", "code")
        self._registry.refresh()
        assert len(self._registry.entries) == 2

    def test_lookup_by_path(self) -> None:
        self._manager.save("01_planning/plan.md", "content")
        self._registry.refresh()
        entry = self._registry.lookup("01_planning/plan.md")
        assert entry is not None
        assert entry.department == "planner"
        assert entry.logical_name == "Plan"

    def test_lookup_missing(self) -> None:
        assert self._registry.lookup("nonexistent.md") is None

    def test_lookup_logical(self) -> None:
        self._manager.save("02_requirements/prd.md", "prd")
        self._registry.refresh()
        entries = self._registry.lookup_logical("Prd")
        assert len(entries) == 1

    def test_by_department(self) -> None:
        self._manager.save("01_planning/a.md", "a")
        self._manager.save("04_engineering/b.py", "b")
        self._manager.save("06_delivery/c.md", "c")
        self._registry.refresh()
        eng = self._registry.by_department("engineering")
        assert len(eng) == 1
        assert eng[0].relative_path == "04_engineering/b.py"

    def test_search(self) -> None:
        self._manager.save("01_planning/execution_plan.md", "plan")
        self._manager.save("04_engineering/generated/main.py", "main")
        self._registry.refresh()
        results = self._registry.search("main")
        assert len(results) >= 1
        assert any("main.py" in e.relative_path for e in results)

    def test_to_dict(self) -> None:
        self._manager.save("01_planning/p.md", "p")
        self._registry.refresh()
        d = self._registry.to_dict()
        assert "01_planning/p.md" in d

    def test_infer_department_unknown(self) -> None:
        dept = self._registry._infer_department("other/file.txt")
        assert dept == "unknown"

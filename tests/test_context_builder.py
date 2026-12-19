"""Tests for the ContextBuilder."""

from __future__ import annotations

import tempfile
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry
from core.context_builder import ContextBuilder, ContextPackage
from core.memory import MemoryManager
from core.project import Project


class TestContextBuilder:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self._manager = ArtifactManager(self._tmp)
        self._memory = MemoryManager()
        self._registry = ArtifactRegistry(self._manager)
        self._builder = ContextBuilder(self._memory, self._registry, self._manager)

    def test_build_basic(self) -> None:
        project = Project(name="test", idea="Build an app")
        ctx = self._builder.build("engineering", project)
        assert isinstance(ctx, ContextPackage)
        assert ctx.department == "engineering"
        assert ctx.project_name == "test"
        assert ctx.project_idea == "Build an app"

    def test_build_includes_decisions(self) -> None:
        self._memory.store_decision("arch", "Use Python")
        project = Project(idea="app")
        ctx = self._builder.build("engineering", project)
        assert len(ctx.decisions) == 1
        assert ctx.decisions[0]["decision"] == "Use Python"

    def test_build_includes_constraints(self) -> None:
        self._memory.store_constraint("Fast delivery", source="stakeholder")
        project = Project(idea="app")
        ctx = self._builder.build("engineering", project)
        assert len(ctx.constraints) == 1

    def test_build_excludes_current_summary(self) -> None:
        self._memory.store_summary("planner", "plan")
        self._memory.store_summary("product", "prd")
        project = Project(idea="app")
        ctx = self._builder.build("product", project)
        assert "planner" in ctx.summaries
        assert "product" not in ctx.summaries

    def test_build_prior_artifacts(self) -> None:
        self._manager.save("01_planning/plan.md", "content")
        self._registry.refresh()
        project = Project(idea="app", artifacts={"plan": "01_planning/plan.md"})
        ctx = self._builder.build("engineering", project)
        assert "plan" in ctx.prior_artifacts

    def test_format_output(self) -> None:
        self._memory.store_decision("tech", "Python")
        self._memory.store_constraint("Fast", source="user")
        project = Project(name="MyApp", idea="Build something")
        ctx = self._builder.build("engineering", project)
        text = ctx.format()
        assert "MyApp" in text
        assert "Build something" in text
        assert "Python" in text
        assert "Fast" in text

    def test_to_dict(self) -> None:
        project = Project(idea="app")
        ctx = self._builder.build("test", project)
        d = ctx.to_dict()
        assert d["department"] == "test"
        assert d["project_idea"] == "app"

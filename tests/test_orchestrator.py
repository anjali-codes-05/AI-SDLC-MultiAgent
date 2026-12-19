"""Tests for the WorkflowOrchestrator."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import pytest

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.memory import MemoryManager
from core.orchestrator import WorkflowOrchestrator
from core.project import Project, ProjectStatus
from core.workflow import Workflow, WorkflowStep


class _MockDepartment(Department):
    """Department that appends its name to project memory for test assertions."""

    def __init__(self, name: str) -> None:
        super().__init__(name=name, llm=None)  # type: ignore[arg-type]

    def generate(self, project: Project) -> Project:
        visited: list[str] = list(project.memory.get("visited", []))
        visited.append(self.name)
        return replace(
            project,
            status=ProjectStatus.COMPLETED,
            memory={**project.memory, "visited": visited},
        )


class TestWorkflowOrchestrator:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self.artifact_manager = ArtifactManager(self._tmp)
        self.memory_manager = MemoryManager()

    def test_empty_workflow(self) -> None:
        wf = Workflow(steps=[])
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        project = Project(idea="test")
        result = orch.run(project)
        assert result.idea == "test"

    def test_single_step(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="step1", owner="dept1", produces="out")])
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        orch.register(_MockDepartment("dept1"))
        result = orch.run(Project(idea="test"))
        assert result.memory["visited"] == ["dept1"]

    def test_multi_step_ordering(self) -> None:
        wf = Workflow(
            steps=[
                WorkflowStep(name="a", owner="dept_a", produces="a"),
                WorkflowStep(name="b", owner="dept_b", produces="b"),
                WorkflowStep(name="c", owner="dept_c", produces="c"),
            ],
        )
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        orch.register(_MockDepartment("dept_a"))
        orch.register(_MockDepartment("dept_b"))
        orch.register(_MockDepartment("dept_c"))
        result = orch.run(Project(idea="test"))
        assert result.memory["visited"] == ["dept_a", "dept_b", "dept_c"]

    def test_skips_disabled_steps(self) -> None:
        wf = Workflow(
            steps=[
                WorkflowStep(name="a", owner="dept_a", produces="a", enabled=True),
                WorkflowStep(name="b", owner="dept_b", produces="b", enabled=False),
                WorkflowStep(name="c", owner="dept_c", produces="c", enabled=True),
            ],
        )
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        orch.register(_MockDepartment("dept_a"))
        orch.register(_MockDepartment("dept_b"))
        orch.register(_MockDepartment("dept_c"))
        result = orch.run(Project(idea="test"))
        assert result.memory["visited"] == ["dept_a", "dept_c"]

    def test_missing_department_raises(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="x", owner="missing", produces="x")])
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        with pytest.raises(KeyError):
            orch.run(Project(idea="test"))

    def test_register_overwrites(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="s", owner="same", produces="s")])
        orch = WorkflowOrchestrator(wf, self.artifact_manager, self.memory_manager)
        orch.register(_MockDepartment("same"))
        orch.register(_MockDepartment("same"))
        result = orch.run(Project(idea="test"))
        assert result.memory["visited"] == ["same"]

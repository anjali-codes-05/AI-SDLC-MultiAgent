"""Tests for WorkflowOrchestrator Sprint 8 extensions."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import pytest

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry
from core.config import Config
from core.context_builder import ContextBuilder
from core.department import Department
from core.history import ExecutionHistory
from core.memory import MemoryManager
from core.orchestrator import WorkflowOrchestrator
from core.project import Project, ProjectStatus
from core.workflow import Workflow, WorkflowStep


class _MockDepartment(Department):
    """Department that appends its name to project memory."""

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


class _FailingDepartment(Department):
    """Department that always raises."""

    def __init__(self, name: str) -> None:
        super().__init__(name=name, llm=None)  # type: ignore[arg-type]

    def generate(self, project: Project) -> Project:
        raise RuntimeError(f"{self.name} failed")


class TestOrchestratorRetry:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self._am = ArtifactManager(self._tmp)
        self._mm = MemoryManager()
        self._reg = ArtifactRegistry(self._am)
        self._ctx = ContextBuilder(self._mm, self._reg, self._am)

    def test_default_config_disables_approval(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="a", owner="dept_a", produces="x")])
        orch = WorkflowOrchestrator(wf, self._am, self._mm)
        assert orch._config.approval_required is False
        assert orch._config.max_retries == 1

    def test_custom_config(self) -> None:
        cfg = Config(
            openrouter_api_key="k",
            openrouter_base_url="u",
            model_name="m",
            approval_required=True,
            max_retries=5,
            continue_on_error=True,
            history_enabled=True,
        )
        wf = Workflow(steps=[WorkflowStep(name="s", owner="d", produces="x")])
        orch = WorkflowOrchestrator(wf, self._am, self._mm, config=cfg)
        assert orch._config.max_retries == 5
        assert orch._config.continue_on_error is True

    def test_retry_on_failure(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="s", owner="fail", produces="x")])
        cfg = Config(
            openrouter_api_key="k",
            openrouter_base_url="u",
            model_name="m",
            max_retries=3,
            continue_on_error=False,
            approval_required=False,
            history_enabled=False,
        )
        orch = WorkflowOrchestrator(wf, self._am, self._mm, config=cfg)
        orch.register(_FailingDepartment("fail"))
        with pytest.raises(RuntimeError, match="Pipeline failed"):
            orch.run(Project(idea="test"))

    def test_continue_on_error(self) -> None:
        wf = Workflow(steps=[
            WorkflowStep(name="a", owner="dept_a", produces="x"),
            WorkflowStep(name="b", owner="dept_b", produces="y"),
        ])
        cfg = Config(
            openrouter_api_key="k",
            openrouter_base_url="u",
            model_name="m",
            max_retries=1,
            continue_on_error=True,
            approval_required=False,
            history_enabled=False,
        )
        orch = WorkflowOrchestrator(wf, self._am, self._mm, config=cfg)
        orch.register(_MockDepartment("dept_a"))
        orch.register(_FailingDepartment("dept_b"))
        result = orch.run(Project(idea="test"))
        assert result.status == ProjectStatus.FAILED
        assert "failure_reason" in result.metadata

    def test_context_injected_into_memory(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="s", owner="dept_a", produces="x")])
        orch = WorkflowOrchestrator(wf, self._am, self._mm)
        orch.register(_MockDepartment("dept_a"))
        result = orch.run(Project(idea="test"))
        assert "_compiled_context" in result.memory

    def test_history_tracks_success(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="s", owner="dept_a", produces="x")])
        hist = ExecutionHistory(enabled=True)
        orch = WorkflowOrchestrator(wf, self._am, self._mm, history=hist)
        orch.register(_MockDepartment("dept_a"))
        orch.run(Project(idea="test"))
        assert len(hist.records) == 1
        assert hist.records[0].success is True

    def test_history_tracks_failure(self) -> None:
        wf = Workflow(steps=[WorkflowStep(name="s", owner="fail", produces="x")])
        hist = ExecutionHistory(enabled=True)
        cfg = Config(
            openrouter_api_key="k",
            openrouter_base_url="u",
            model_name="m",
            max_retries=1,
            continue_on_error=True,
            approval_required=False,
            history_enabled=True,
        )
        orch = WorkflowOrchestrator(wf, self._am, self._mm, config=cfg, history=hist)
        orch.register(_FailingDepartment("fail"))
        orch.run(Project(idea="test"))
        assert len(hist.records) == 1
        assert hist.records[0].success is False

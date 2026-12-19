"""Tests for the Workflow domain model."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from core.workflow import Workflow, WorkflowStep


class TestWorkflowStep:
    def test_create_step(self) -> None:
        step = WorkflowStep(name="planning", owner="planner", produces="plan.md")
        assert step.name == "planning"
        assert step.owner == "planner"
        assert step.produces == "plan.md"
        assert step.depends_on == []
        assert step.enabled is True

    def test_step_disabled(self) -> None:
        step = WorkflowStep(name="skip", owner="test", produces="out.md", enabled=False)
        assert step.enabled is False

    def test_step_with_dependencies(self) -> None:
        step = WorkflowStep(
            name="engineering",
            owner="engineering",
            produces="code",
            depends_on=["planning", "architecture"],
        )
        assert step.depends_on == ["planning", "architecture"]


class TestWorkflow:
    def test_empty_workflow(self) -> None:
        wf = Workflow()
        assert wf.name == "default"
        assert wf.steps == []

    def test_workflow_with_steps(self) -> None:
        steps = [
            WorkflowStep(name="a", owner="dept_a", produces="a.md"),
            WorkflowStep(name="b", owner="dept_b", produces="b.md"),
        ]
        wf = Workflow(name="test", steps=steps)
        assert wf.name == "test"
        assert len(wf.steps) == 2

    def test_workflow_is_frozen(self) -> None:
        wf = Workflow()
        with pytest.raises(FrozenInstanceError):
            wf.name = "changed"  # type: ignore[misc]

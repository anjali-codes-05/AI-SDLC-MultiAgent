from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class WorkflowStep:
    """
    Represents a single stage in the SDLC workflow.

    Each workflow step is owned by one department and is responsible for
    producing a single primary artifact. The orchestrator executes workflow
    steps according to their dependency graph.
    """

    name: str
    owner: str
    produces: str
    depends_on: list[str] = field(default_factory=list)
    enabled: bool = True


@dataclass(frozen=True, slots=True)
class Workflow:
    """
    Represents an executable workflow for a software project.

    A Workflow is an ordered collection of WorkflowSteps that together define
    the SDLC execution plan. The Planner creates a workflow and the
    Orchestrator executes it one step at a time while respecting declared
    dependencies.
    """

    name: str = "default"
    steps: list[WorkflowStep] = field(default_factory=list)
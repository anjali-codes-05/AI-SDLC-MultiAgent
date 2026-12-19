from __future__ import annotations

import logging
from dataclasses import replace

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry
from core.config import Config
from core.context_builder import ContextBuilder
from core.cost_tracker import CostTracker
from core.history import ExecutionHistory
from core.model_router import ModelRouter
from core.llm_service import MultiProviderLLMService
from core.memory import MemoryManager
from core.orchestrator import WorkflowOrchestrator
from core.project import Project, ProjectStatus
from core.workflow import Workflow, WorkflowStep
from departments.planner import PlannerDepartment
from departments.product import ProductDepartment
from departments.architecture import ArchitectureDepartment
from departments.engineering import EngineeringDepartment
from departments.quality import QualityDepartment
from departments.delivery import DeliveryDepartment

from cli.session import SessionState, save_session, load_session
from cli.display import (
    console,
    print_step_header,
    print_step_result,
    print_step_skipped,
    print_pipeline_result,
    print_error,
)

log = logging.getLogger(__name__)


def build_default_workflow() -> Workflow:
    """Return the standard 6-step SDLC workflow."""
    return Workflow(
        name="default",
        steps=[
            WorkflowStep(
                name="planning", owner="planner",
                produces="execution_plan.md", enabled=True,
            ),
            WorkflowStep(
                name="requirements", owner="product",
                produces="prd.md", enabled=True,
            ),
            WorkflowStep(
                name="architecture", owner="architecture",
                produces="architecture.md", enabled=True,
            ),
            WorkflowStep(
                name="engineering", owner="engineering",
                produces="implementation.md", enabled=True,
            ),
            WorkflowStep(
                name="quality", owner="quality",
                produces="test_plan.md", enabled=True,
            ),
            WorkflowStep(
                name="delivery", owner="delivery",
                produces="README.md", enabled=True,
            ),
        ],
    )


def build_services(
    config: Config,
) -> tuple[
    ArtifactManager,
    MemoryManager,
    MultiProviderLLMService,
    ArtifactRegistry,
    ContextBuilder,
    ExecutionHistory,
    ModelRouter,
    CostTracker,
]:
    """Create and return the core service instances."""
    artifact_manager = ArtifactManager("artifacts")
    memory_manager = MemoryManager()
    router = ModelRouter()
    tracker = CostTracker()
    llm_service = MultiProviderLLMService(
        config, department="*", router=router, tracker=tracker,
    )
    artifact_registry = ArtifactRegistry(artifact_manager)
    context_builder = ContextBuilder(
        memory_manager, artifact_registry, artifact_manager
    )
    history = ExecutionHistory(
        artifact_manager=artifact_manager,
        enabled=config.history_enabled,
    )
    return (
        artifact_manager,
        memory_manager,
        llm_service,
        artifact_registry,
        context_builder,
        history,
        router,
        tracker,
    )


def _build_dept_llm(
    config: Config,
    department: str,
    router: ModelRouter,
    tracker: CostTracker,
) -> MultiProviderLLMService:
    """Create a :class:`MultiProviderLLMService` bound to a department."""
    return MultiProviderLLMService(
        config,
        department=department,
        router=router,
        tracker=tracker,
    )


def build_orchestrator(
    config: Config,
    workflow: Workflow,
    artifact_manager: ArtifactManager,
    memory_manager: MemoryManager,
    artifact_registry: ArtifactRegistry,
    context_builder: ContextBuilder,
    history: ExecutionHistory,
    router: ModelRouter | None = None,
    tracker: CostTracker | None = None,
) -> WorkflowOrchestrator:
    """Build and register all departments on an orchestrator.

    Each department receives its own :class:`MultiProviderLLMService`
    pre-configured with the department's routing rules from
    ``config/models.yaml``.
    """
    _router = router or ModelRouter()
    _tracker = tracker or CostTracker()

    orch = WorkflowOrchestrator(
        workflow=workflow,
        artifact_manager=artifact_manager,
        memory_manager=memory_manager,
        config=config,
        artifact_registry=artifact_registry,
        context_builder=context_builder,
        history=history,
    )

    _DEPT_CLASSES: list[tuple[str, type]] = [
        ("planner", PlannerDepartment),
        ("product", ProductDepartment),
        ("architecture", ArchitectureDepartment),
        ("engineering", EngineeringDepartment),
        ("quality", QualityDepartment),
        ("delivery", DeliveryDepartment),
    ]

    for dept_name, dept_class in _DEPT_CLASSES:
        llm = _build_dept_llm(config, dept_name, _router, _tracker)
        orch.register(dept_class(llm=llm, artifacts=artifact_manager))

    return orch


def run_pipeline(
    config: Config,
    project: Project,
    workflow: Workflow,
    history: ExecutionHistory,
    artifact_manager: ArtifactManager,
    memory_manager: MemoryManager,
    artifact_registry: ArtifactRegistry,
    context_builder: ContextBuilder,
    router: ModelRouter | None = None,
    tracker: CostTracker | None = None,
) -> Project:
    """Execute the pipeline with progress display.

    Each step is rendered with a status line, elapsed time, and
    a session snapshot is saved after every successful step.
    """
    orch = build_orchestrator(
        config=config,
        workflow=workflow,
        artifact_manager=artifact_manager,
        memory_manager=memory_manager,
        artifact_registry=artifact_registry,
        context_builder=context_builder,
        history=history,
        router=router,
        tracker=tracker,
    )

    enabled = [s for s in workflow.steps if s.enabled]
    total = len(enabled)
    current = project
    step_index = 0

    for step in workflow.steps:
        if not step.enabled:
            print_step_skipped(step.owner)
            continue

        step_index += 1
        print_step_header(step_index, total, step.owner)

        try:
            current = orch.run_step(step, current)
        except (RuntimeError, KeyboardInterrupt) as exc:
            print_error(str(exc))
            return current

        duration = history.records[-1].duration_ms if history.records else 0
        success = current.status != ProjectStatus.FAILED
        failure_reason = current.metadata.get("failure_reason", "") if success is False else ""

        print_step_result(success, duration, failure_reason)

        if success:
            state = SessionState.from_project(current, last_step=step.name)
            save_session(artifact_manager, state)

        if not success and not config.continue_on_error:
            break

    summary = history.summary()
    print_pipeline_result(current.status, summary)
    return current

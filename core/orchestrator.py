from __future__ import annotations

import logging
import time

log = logging.getLogger(__name__)

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry
from core.config import Config
from core.context_builder import ContextBuilder
from core.department import Department
from core.history import ExecutionHistory
from core.memory import MemoryManager
from core.project import Project, ProjectStatus
from core.workflow import Workflow


class WorkflowOrchestrator:
    """Executes a multi-agent SDLC pipeline by routing work through
    registered departments according to a :class:`Workflow` definition.

    The orchestrator owns the execution loop: it reads the ordered list of
    workflow steps, skips those that are disabled, looks up the matching
    department from its registry, and calls ``department.execute(project)``
    to advance the project through the pipeline.

    Sprint 8 extensions include:
    - Shared-memory context injection via :class:`ContextBuilder`.
    - Automatic artifact discovery via :class:`ArtifactRegistry`.
    - Execution tracking via :class:`ExecutionHistory`.
    - Configurable retry logic for transient failures.
    - Optional human approval gates before critical steps.
    - Continue-on-error mode for fault-tolerant pipelines.

    Args:
        workflow: The workflow definition whose steps dictate execution
            order.
        artifact_manager: Persistence layer for department output artifacts.
        memory_manager: Shared in-memory context store accessible to all
            departments during the run.
        config: Application configuration (retry, approval, history
            settings).  If ``None``, a default config is created with all
            optional features disabled.
        artifact_registry: Registry that auto-discovers and indexes
            artifacts.  Created automatically if not provided.
        context_builder: Assembles structured context packages for each
            department.  Created automatically if not provided.
        history: Tracks execution times, success, and failure reasons.
            Created automatically if not provided.
    """

    _APPROVAL_STEPS = {"architecture", "engineering", "delivery"}

    def __init__(
        self,
        workflow: Workflow,
        artifact_manager: ArtifactManager,
        memory_manager: MemoryManager,
        config: Config | None = None,
        artifact_registry: ArtifactRegistry | None = None,
        context_builder: ContextBuilder | None = None,
        history: ExecutionHistory | None = None,
    ) -> None:
        self._workflow = workflow
        self._artifact_manager = artifact_manager
        self._memory_manager = memory_manager
        self._config = config or self._default_config()
        self._registry: dict[str, Department] = {}

        if artifact_registry is not None:
            self._artifact_registry = artifact_registry
        else:
            from core.artifact_registry import ArtifactRegistry as _Reg

            self._artifact_registry = _Reg(artifact_manager)

        if context_builder is not None:
            self._context_builder = context_builder
        else:
            from core.context_builder import ContextBuilder as _CtxBuilder

            self._context_builder = _CtxBuilder(
                memory_manager, self._artifact_registry, artifact_manager
            )

        if history is not None:
            self._history = history
        else:
            self._history = ExecutionHistory(
                artifact_manager=artifact_manager,
                enabled=self._config.history_enabled,
            )

    @staticmethod
    def _default_config() -> Config:
        """Return a Config with all optional features disabled.

        Used when no Config is provided (e.g. in tests) to avoid
        requiring environment variables.
        """
        return Config(
            openrouter_api_key="",
            openrouter_base_url="",
            model_name="",
            approval_required=False,
            max_retries=1,
            continue_on_error=False,
            history_enabled=False,
        )

    def register(self, department: Department) -> None:
        """Register a department so it can be assigned to workflow steps.

        The department is stored keyed by ``department.name``. Registering
        a second department with the same name silently overwrites the
        previous entry.

        Args:
            department: A ``Department`` instance ready to process projects.
        """
        self._registry[department.name] = department

    def run(self, project: Project) -> Project:
        """Execute every enabled workflow step in order.

        Delegates to :meth:`run_step` for each step so that callers
        can also drive execution one step at a time.

        Args:
            project: The initial project to start the pipeline with.

        Returns:
            The final project after all enabled steps have completed.

        Raises:
            KeyError: If a step references an ``owner`` that has not been
                registered.
            RuntimeError: If a step fails and ``continue_on_error`` is
                ``False``.
        """
        current = project

        for step in self._workflow.steps:
            if not step.enabled:
                continue
            current = self.run_step(step, current)

        self._history.persist()
        return current

    def run_step(self, step: WorkflowStep, project: Project) -> Project:
        """Execute a single workflow step on the given project.

        This method performs all per-step processing:
        approval gate, context injection, retry logic, and history
        tracking.  It is used by :meth:`run` internally and is also
        exposed so that the CLI can display per-step progress.

        Args:
            step: The workflow step to execute.
            project: The project at the point just before this step.

        Returns:
            The project after the step has been processed (whether it
            succeeded or failed).

        Raises:
            KeyError: If the step's ``owner`` has not been registered.
            RuntimeError: If the step fails and ``continue_on_error`` is
                ``False``.

        .. versionadded:: Sprint 9
        """
        from core.workflow import WorkflowStep

        department = self._registry.get(step.owner)
        if department is None:
            raise KeyError(
                f"No department registered for workflow step "
                f"'{step.name}' (owner: '{step.owner}'). "
                f"Available: {list(self._registry)}."
            )

        # ── Human approval gate ──────────────────────────────────
        if self._config.approval_required and step.owner in self._APPROVAL_STEPS:
            self._request_approval(step.owner, step.name)

        # ── Context injection ────────────────────────────────────
        ctx = self._context_builder.build(step.owner, project)
        current = self._inject_context(project, ctx)

        # ── Artifact discovery ───────────────────────────────────
        self._artifact_registry.refresh()

        # ── Execution with retry ─────────────────────────────────
        self._history.start_record(step.owner)
        success = False
        last_error: Exception | None = None

        for attempt in range(1, self._config.max_retries + 1):
            try:
                current = department.execute(current)
                success = True
                break
            except Exception as exc:
                last_error = exc
                if attempt < self._config.max_retries:
                    log.warning(
                        "[%s] attempt %d failed: %s. Retrying...",
                        step.owner, attempt, exc,
                    )
                    time.sleep(1.0 * attempt)
                else:
                    log.error(
                        "[%s] all %d attempts failed.",
                        step.owner, self._config.max_retries,
                    )

        # ── History & error handling ────────────────────────────
        if success:
            self._history.finish_record(success=True)
            self._memory_manager.store_summary(
                step.owner,
                f"Completed {step.name} — produced {step.produces}.",
            )
            self._artifact_registry.refresh()
        else:
            reason = str(last_error) if last_error else "Unknown error"
            self._history.finish_record(success=False, failure_reason=reason)
            current = self._mark_failed(current, reason)

            if not self._config.continue_on_error:
                raise RuntimeError(
                    f"Pipeline failed at step '{step.name}' "
                    f"(owner: '{step.owner}'): {reason}"
                ) from last_error

        return current

    # ── internal helpers ─────────────────────────────────────────────

    def _request_approval(self, owner: str, step_name: str) -> None:
        """Prompt the user for approval before a critical step."""
        print(f"\n=== Approval Required: {step_name} ({owner}) ===")
        answer = input("Proceed with this step? (y/N): ").strip().lower()
        if answer not in ("y", "yes"):
            print(f"  Step '{step_name}' cancelled by user.")
            raise RuntimeError(
                f"Pipeline cancelled by user at step '{step_name}'."
            )
        print(f"  Proceeding with '{step_name}'...\n")

    def _inject_context(self, project: Project, ctx: object) -> Project:
        """Store the context package in project memory for department use.

        Uses ``dataclasses.replace`` to keep the project frozen.
        """
        from dataclasses import replace

        return replace(
            project,
            memory={
                **project.memory,
                "_compiled_context": ctx,
            },
        )

    @staticmethod
    def _mark_failed(project: Project, reason: str) -> Project:
        """Return a new project with status set to FAILED."""
        from dataclasses import replace

        return replace(
            project,
            status=ProjectStatus.FAILED,
            metadata={
                **project.metadata,
                "failure_reason": reason,
            },
        )

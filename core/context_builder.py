from __future__ import annotations

from typing import Any

from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry
from core.memory import MemoryManager
from core.project import Project


class ContextPackage:
    """Structured context assembled for a department before execution.

    Attributes:
        department: The target department name.
        project_name: Human-readable project name.
        project_idea: The original user-provided idea.
        project_status: Current project lifecycle stage.
        decisions: List of decisions recorded in shared memory.
        constraints: List of constraints recorded in shared memory.
        summaries: Summaries from previously executed departments.
        prior_artifacts: Paths of artifacts produced by earlier
            departments, keyed by logical name.
        raw_memory: All remaining key-value pairs from shared memory
            that are not covered by the structured fields above.
    """

    def __init__(
        self,
        department: str,
        project_name: str,
        project_idea: str,
        project_status: str,
        decisions: list[dict[str, Any]],
        constraints: list[dict[str, Any]],
        summaries: dict[str, str],
        prior_artifacts: dict[str, str],
        raw_memory: dict[str, Any],
    ) -> None:
        self.department = department
        self.project_name = project_name
        self.project_idea = project_idea
        self.project_status = project_status
        self.decisions = decisions
        self.constraints = constraints
        self.summaries = summaries
        self.prior_artifacts = prior_artifacts
        self.raw_memory = raw_memory

    def format(self) -> str:
        """Render the context package as a formatted text block.

        This is the string that gets injected into the department's
        prompt so it has full awareness of the project state.
        """
        lines: list[str] = [
            f"Project: {self.project_name}",
            f"Status: {self.project_status}",
            f"Department: {self.department}",
            "",
            "--- Original Idea ---",
            self.project_idea,
        ]

        if self.decisions:
            lines.extend(["", "--- Decisions ---"])
            for d in self.decisions:
                lines.append(f"- [{d['category']}] {d['decision']}")
                if d.get("details"):
                    lines.append(f"  Details: {d['details']}")

        if self.constraints:
            lines.extend(["", "--- Constraints ---"])
            for c in self.constraints:
                lines.append(f"- ({c['source']}) {c['constraint']}")

        if self.summaries:
            lines.extend(["", "--- Previous Department Summaries ---"])
            for dept, summary in self.summaries.items():
                lines.append(f"[{dept}]")
                lines.append(summary)
                lines.append("")

        if self.prior_artifacts:
            lines.extend(["", "--- Previous Artifacts ---"])
            for name, path in self.prior_artifacts.items():
                lines.append(f"  {name}: {path}")

        return "\n".join(lines).strip()

    def to_dict(self) -> dict[str, Any]:
        """Return the context as a plain dictionary."""
        return {
            "department": self.department,
            "project_name": self.project_name,
            "project_idea": self.project_idea,
            "project_status": self.project_status,
            "decisions": self.decisions,
            "constraints": self.constraints,
            "summaries": self.summaries,
            "prior_artifacts": self.prior_artifacts,
            "raw_memory": self.raw_memory,
        }


class ContextBuilder:
    """Assembles concise context for each department before execution.

    The builder reads from shared memory, the artifact registry, and
    the current project to produce a :class:`ContextPackage` that
    replaces the raw project object as the department's information
    source.

    Args:
        memory: Shared memory manager holding decisions, constraints,
            and summaries.
        registry: Artifact registry indexing all produced artifacts.
        artifact_manager: Manager used to load artifact content when
            needed.
    """

    def __init__(
        self,
        memory: MemoryManager,
        registry: ArtifactRegistry,
        artifact_manager: ArtifactManager,
    ) -> None:
        self._memory = memory
        self._registry = registry
        self._artifact_manager = artifact_manager

    def build(
        self, department: str, project: Project
    ) -> ContextPackage:
        """Build a context package for the given department.

        Args:
            department: The name of the department about to execute.
            project: The current project state.

        Returns:
            A fully populated ``ContextPackage``.
        """
        ctx = self._memory.retrieve_context(department=department)

        prior_artifacts: dict[str, str] = {}
        for name, path in project.artifacts.items():
            entry = self._registry.lookup(path)
            if entry is not None:
                prior_artifacts[name] = path

        return ContextPackage(
            department=department,
            project_name=project.name,
            project_idea=project.idea,
            project_status=project.status.value,
            decisions=ctx["decisions"],
            constraints=ctx["constraints"],
            summaries=ctx["summaries"],
            prior_artifacts=prior_artifacts,
            raw_memory=ctx["raw"],
        )

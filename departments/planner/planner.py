from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class PlannerDepartment(Department):
    """First department in the SDLC pipeline.

    The PlannerDepartment analyses the user's raw product idea and produces
    a structured execution plan. It does not design software or write code;
    it determines the project type, complexity, required departments, and
    the recommended SDLC workflow.

    The plan is saved as an artifact and the project's artifact map and
    status are updated to reflect the completed planning stage.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="planner", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Analyse the user's idea and produce a structured execution plan.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the response as an artifact to ``01_planning/execution_plan.md``.
          5. Returns a new immutable ``Project`` with status set to
             ``PLANNING`` and the artifact path recorded.

        Args:
            project: The initial project containing at least the ``idea``.

        Returns:
            A new ``Project`` with status ``PLANNING`` and the execution
            plan artifact registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If the artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Planner prompt not found at '{prompt_path}'. "
                "Ensure departments/planner/prompt.md exists."
            )

        planner_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=planner_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "PlannerDepartment received an empty response from the LLM."
            )

        saved_path = self.artifacts.save(
            "01_planning/execution_plan.md",
            response,
        )

        return replace(
            project,
            status=ProjectStatus.PLANNING,
            artifacts={
                **project.artifacts,
                "execution_plan": str(saved_path),
            },
        )

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class ProductDepartment(Department):
    """Second department in the SDLC pipeline.

    The ProductDepartment takes the execution plan produced by the Planner
    and produces a detailed Product Requirements Document (PRD). It defines
    user stories, acceptance criteria, feature prioritisation, and
    functional requirements for the software project.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="product", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Analyse the project idea and produce a Product Requirements Document.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the response as an artifact to ``02_requirements/prd.md``.
          5. Returns a new immutable ``Project`` with status set to
             ``PRODUCT`` and the artifact path recorded.

        Args:
            project: The current project containing the original idea.

        Returns:
            A new ``Project`` with status ``PRODUCT`` and the PRD artifact
            registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If the artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Product prompt not found at '{prompt_path}'. "
                "Ensure departments/product/prompt.md exists."
            )

        product_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=product_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "ProductDepartment received an empty response from the LLM."
            )

        saved_path = self.artifacts.save(
            "02_requirements/prd.md",
            response,
        )

        return replace(
            project,
            status=ProjectStatus.PRODUCT,
            artifacts={
                **project.artifacts,
                "prd": str(saved_path),
            },
        )

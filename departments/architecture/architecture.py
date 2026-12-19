from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class ArchitectureDepartment(Department):
    """Third department in the SDLC pipeline.

    The ArchitectureDepartment takes the PRD from the Product department
    and produces a detailed architecture design document. It defines the
    system context, component architecture, technology stack, API
    contracts, data models, and key architectural decisions.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="architecture", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Analyse the project requirements and produce an architecture design.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the response as an artifact to ``03_architecture/architecture.md``.
          5. Returns a new immutable ``Project`` with status set to
             ``ARCHITECTURE`` and the artifact path recorded.

        Args:
            project: The current project with requirements defined.

        Returns:
            A new ``Project`` with status ``ARCHITECTURE`` and the
            architecture design artifact registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If the artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Architecture prompt not found at '{prompt_path}'. "
                "Ensure departments/architecture/prompt.md exists."
            )

        arch_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=arch_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "ArchitectureDepartment received an empty response from the LLM."
            )

        saved_path = self.artifacts.save(
            "03_architecture/architecture.md",
            response,
        )

        return replace(
            project,
            status=ProjectStatus.ARCHITECTURE,
            artifacts={
                **project.artifacts,
                "architecture": str(saved_path),
            },
        )

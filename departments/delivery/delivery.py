from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class DeliveryDepartment(Department):
    """Sixth and final department in the SDLC pipeline.

    The DeliveryDepartment takes all prior artifacts and produces the
    final documentation assets: a project README and a deployment guide.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="delivery", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Produce final documentation and delivery artifacts.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the response parts as ``06_delivery/README.md`` and
             ``06_delivery/deployment_guide.md`` using ``--- FILE:``
             delimiters.
          5. Returns a new immutable ``Project`` with status set to
             ``DELIVERY`` and both artifact paths recorded.

        Args:
            project: The completed project with all prior artifacts.

        Returns:
            A new ``Project`` with status ``DELIVERY`` and the delivery
            artifacts registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If any artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Delivery prompt not found at '{prompt_path}'. "
                "Ensure departments/delivery/prompt.md exists."
            )

        delivery_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=delivery_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "DeliveryDepartment received an empty response from the LLM."
            )

        new_artifacts = dict(project.artifacts)

        files = self._extract_files(response)
        if files:
            for rel_path in files:
                new_artifacts[rel_path] = rel_path
        else:
            saved = self.artifacts.save("06_delivery/README.md", response)
            new_artifacts["README.md"] = str(saved)

        return replace(
            project,
            status=ProjectStatus.DELIVERY,
            artifacts=new_artifacts,
        )

    def _extract_files(self, response: str) -> dict[str, str]:
        """Parse ``--- FILE: <path> ---`` delimited sections and save them.

        Args:
            response: The full LLM response text.

        Returns:
            A dict mapping logical names to relative artifact paths.
        """
        pattern = re.compile(
            r"^---\s+FILE:\s+(.+?)\s+---\s*$\n(.+?)(?=^---\s+FILE:\s|\Z)",
            re.MULTILINE | re.DOTALL,
        )
        saved: dict[str, str] = {}
        for match in pattern.finditer(response):
            file_key = match.group(1).strip()
            content = match.group(2).strip()
            rel = f"06_delivery/{file_key}"
            self.artifacts.save(rel, content)
            saved[file_key.replace(".md", "")] = rel
        return saved

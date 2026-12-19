from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class QualityDepartment(Department):
    """Fifth department in the SDLC pipeline.

    The QualityDepartment reviews outputs from all previous departments
    and produces a test plan and a quality review report. It validates
    that requirements are testable, architecture is sound, and the
    implementation follows best practices.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="quality", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Review the project and produce test plan and quality review.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the response parts as ``05_quality/test_plan.md`` and
             ``05_quality/review.md`` using ``--- FILE:`` delimiters.
          5. Returns a new immutable ``Project`` with status set to
             ``QUALITY`` and both artifact paths recorded.

        Args:
            project: The current project with implementation complete.

        Returns:
            A new ``Project`` with status ``QUALITY`` and the quality
            artifacts registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If any artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Quality prompt not found at '{prompt_path}'. "
                "Ensure departments/quality/prompt.md exists."
            )

        quality_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=quality_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "QualityDepartment received an empty response from the LLM."
            )

        new_artifacts = dict(project.artifacts)

        # Try to extract delimited sections; fall back to saving whole response
        files = self._extract_files(response)
        if files:
            for rel_path in files:
                new_artifacts[rel_path] = rel_path
        else:
            saved = self.artifacts.save("05_quality/test_plan.md", response)
            new_artifacts["test_plan"] = str(saved)

        return replace(
            project,
            status=ProjectStatus.QUALITY,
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
            rel = f"05_quality/{file_key}"
            self.artifacts.save(rel, content)
            saved[file_key.replace(".md", "")] = rel
        return saved

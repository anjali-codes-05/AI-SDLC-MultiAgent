from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.department import Department
from core.llm import LLMService
from core.project import Project, ProjectStatus


class EngineeringDepartment(Department):
    """Fourth department in the SDLC pipeline.

    The EngineeringDepartment takes the architecture design and produces
    the implementation of the software project. It generates source code
    files extracted from the LLM response and saves them under a
    ``generated/`` directory alongside an implementation overview.
    """

    def __init__(self, llm: LLMService, artifacts: ArtifactManager) -> None:
        super().__init__(name="engineering", llm=llm)
        self.artifacts = artifacts

    def generate(self, project: Project) -> Project:
        """Produce the implementation and extract source files.

        The method:
          1. Loads the department's system prompt from ``prompt.md``.
          2. Calls the LLM with the prompt and the user's project idea.
          3. Validates the LLM response is not empty.
          4. Saves the full response as ``04_engineering/implementation.md``.
          5. Parses ``--- FILE: <path> ---`` delimiters and saves each
             file under ``04_engineering/generated/``.
          6. Returns a new immutable ``Project`` with status set to
             ``ENGINEERING`` and all artifact paths recorded.

        Args:
            project: The current project with architecture defined.

        Returns:
            A new ``Project`` with status ``ENGINEERING`` and the
            implementation artifacts registered.

        Raises:
            FileNotFoundError: If ``prompt.md`` cannot be found.
            RuntimeError: If the LLM returns an empty response.
            OSError: If any artifact cannot be saved.
        """
        prompt_path = Path(__file__).parent / "prompt.md"

        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"Engineering prompt not found at '{prompt_path}'. "
                "Ensure departments/engineering/prompt.md exists."
            )

        eng_prompt = prompt_path.read_text(encoding="utf-8")

        response = self.llm.generate(
            system_prompt=eng_prompt,
            user_prompt=project.idea,
        )

        if not response.strip():
            raise RuntimeError(
                "EngineeringDepartment received an empty response from the LLM."
            )

        impl_path = self.artifacts.save(
            "04_engineering/implementation.md",
            response,
        )

        new_artifacts = dict(project.artifacts)
        new_artifacts["implementation"] = str(impl_path)

        generated = self._extract_files(response)
        for file_path, dest in generated.items():
            new_artifacts[f"generated/{file_path}"] = dest

        return replace(
            project,
            status=ProjectStatus.ENGINEERING,
            artifacts=new_artifacts,
        )

    def _extract_files(self, response: str) -> dict[str, str]:
        """Parse ``--- FILE: <path> ---`` delimited sections and save them.

        Each section is saved under ``04_engineering/generated/<path>``.

        Args:
            response: The full LLM response text.

        Returns:
            A dict mapping file paths to their saved artifact paths.
        """
        pattern = re.compile(
            r"^---\s+FILE:\s+(.+?)\s+---\s*$\n(.+?)(?=^---\s+FILE:\s|\Z)",
            re.MULTILINE | re.DOTALL,
        )
        saved: dict[str, str] = {}
        for match in pattern.finditer(response):
            file_path = match.group(1).strip()
            content = match.group(2).strip()
            dest = f"04_engineering/generated/{file_path}"
            self.artifacts.save(dest, content)
            saved[file_path] = dest
        return saved

from __future__ import annotations

from abc import ABC, abstractmethod

from core.llm import LLMService
from core.project import Project


class Department(ABC):
    """
    Base class for every department participating in the SDLC workflow.

    Every department follows the same execution lifecycle while only
    implementing its own business logic in `generate()`.

    Lifecycle:

        before_execute()
            ↓
        validate_input()
            ↓
        load_context()
            ↓
        generate()
            ↓
        validate_output()
            ↓
        after_execute()

    This follows the Template Method design pattern.
    """

    def __init__(self, name: str, llm: LLMService):
        self.name = name
        self.llm = llm

    def execute(self, project: Project) -> Project:
        """
        Execute the standard department lifecycle.
        """

        self.before_execute(project)

        self.validate_input(project)

        self.load_context(project)

        project = self.generate(project)

        self.validate_output(project)

        self.after_execute(project)

        return project

    def before_execute(self, project: Project) -> None:
        """
        Hook executed before processing begins.

        Intended for logging, metrics, tracing,
        retries, timing, etc.
        """
        pass

    def validate_input(self, project: Project) -> None:
        """
        Validate the incoming project.
        """

        idea = project.idea
        if not idea or not idea.strip():
            raise ValueError("Project idea cannot be empty.")

    def load_context(self, project: Project) -> None:
        """
        Load any required context.

        Later this will integrate with the MemoryManager.
        """
        pass

    @abstractmethod
    def generate(self, project: Project) -> Project:
        """
        Perform the department's work.

        Must return an updated Project.
        """
        raise NotImplementedError

    def validate_output(self, project: Project) -> None:
        """
        Validate the generated project.
        """

        if project is None:
            raise ValueError("Department returned None.")

    def after_execute(self, project: Project) -> None:
        """
        Hook executed after successful completion.

        Intended for logging, metrics,
        notifications, etc.
        """
        pass
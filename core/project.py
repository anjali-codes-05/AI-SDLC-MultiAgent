from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ProjectStatus(str, Enum):
    """
    Represents the current lifecycle stage of a project.
    """

    CREATED = "created"
    PLANNING = "planning"
    PRODUCT = "product"
    ARCHITECTURE = "architecture"
    ENGINEERING = "engineering"
    QUALITY = "quality"
    DELIVERY = "delivery"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class Project:
    """
    Represents a software project throughout its complete SDLC lifecycle.

    The Project is the central domain object passed between all departments.
    Every department reads from it, contributes artifacts, and updates
    project context through the orchestrator.

    Attributes:
        id:
            Unique project identifier.

        name:
            Human-readable project name.

        idea:
            Original software idea provided by the user.

        status:
            Current lifecycle stage.

        workflow:
            Ordered workflow stages to execute.

        artifacts:
            Mapping of artifact names to filesystem paths.

        memory:
            Shared project context used by departments.

        metadata:
            Additional extensible project information.
    """

    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    name: str = ""

    idea: str = ""

    status: ProjectStatus = ProjectStatus.CREATED

    workflow: list[str] = field(default_factory=list)

    artifacts: dict[str, str] = field(default_factory=dict)

    memory: dict[str, Any] = field(default_factory=dict)

    metadata: dict[str, Any] = field(default_factory=dict)
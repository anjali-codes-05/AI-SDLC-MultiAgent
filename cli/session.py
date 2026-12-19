from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

from core.artifact_manager import ArtifactManager
from core.project import Project, ProjectStatus

log = logging.getLogger(__name__)


@dataclass
class SessionState:
    """Serialisable snapshot of a pipeline session.

    Attributes:
        project_id: Unique project identifier.
        project_name: Human-readable project name.
        project_idea: Original user-provided idea.
        status: Current :class:`ProjectStatus` value.
        last_step: Name of the last completed workflow step.
        artifacts: Mapping of artifact names to paths.
        memory: Shared context dict.
        metadata: Additional project metadata.
        created_at: Unix timestamp of session creation.
        updated_at: Unix timestamp of last save.
    """

    project_id: str = ""
    project_name: str = ""
    project_idea: str = ""
    status: str = ProjectStatus.CREATED.value
    last_step: str = ""
    artifacts: dict[str, str] = None  # type: ignore[assignment]
    memory: dict[str, Any] = None  # type: ignore[assignment]
    metadata: dict[str, Any] = None  # type: ignore[assignment]
    created_at: float = 0.0
    updated_at: float = 0.0

    def __post_init__(self) -> None:
        if self.artifacts is None:
            self.artifacts = {}
        if self.memory is None:
            self.memory = {}
        if self.metadata is None:
            self.metadata = {}

    @classmethod
    def from_project(cls, project: Project, last_step: str = "") -> SessionState:
        """Create a session snapshot from a :class:`Project`."""
        return cls(
            project_id=project.id,
            project_name=project.name,
            project_idea=project.idea,
            status=project.status.value,
            last_step=last_step,
            artifacts=dict(project.artifacts),
            memory=dict(project.memory),
            metadata=dict(project.metadata),
            created_at=time.time(),
            updated_at=time.time(),
        )

    def to_project(self) -> Project:
        """Restore a :class:`Project` from this session state."""
        return Project(
            id=self.project_id,
            name=self.project_name,
            idea=self.project_idea,
            status=ProjectStatus(self.status),
            artifacts=dict(self.artifacts),
            memory=dict(self.memory),
            metadata=dict(self.metadata),
        )


SESSION_REL_PATH = "session.json"


def save_session(
    manager: ArtifactManager, state: SessionState
) -> None:
    """Persist session state to ``artifacts/session.json``."""
    state.updated_at = time.time()
    payload = asdict(state)
    content = json.dumps(payload, indent=2, default=str)
    manager.save(SESSION_REL_PATH, content)
    log.info("Session saved (step=%s, status=%s)", state.last_step, state.status)


def load_session(manager: ArtifactManager) -> SessionState | None:
    """Load session state from ``artifacts/session.json``.

    Returns ``None`` if no session exists.
    """
    if not manager.exists(SESSION_REL_PATH):
        return None
    try:
        content = manager.load(SESSION_REL_PATH)
        data = json.loads(content)
        return SessionState(**data)
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        log.warning("Failed to load session: %s", exc)
        return None


def clear_session(manager: ArtifactManager) -> None:
    """Remove the persisted session file."""
    from pathlib import Path as _Path

    path = manager._resolve(SESSION_REL_PATH)
    if path.is_file():
        path.unlink()
        log.info("Session file removed")

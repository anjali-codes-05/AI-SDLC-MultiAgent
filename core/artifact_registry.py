from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.artifact_manager import ArtifactManager


@dataclass(frozen=True)
class ArtifactEntry:
    """Metadata for a single discovered artifact.

    Attributes:
        relative_path: Path relative to the artifacts root.
        absolute_path: Resolved absolute filesystem path.
        size_bytes: File size in bytes at discovery time.
        created_at: Unix timestamp when this entry was created.
        department: The department name inferred from the directory
            prefix, or ``"unknown"``.
        logical_name: A human-friendly name derived from the filename
            without extension.
    """

    relative_path: str
    absolute_path: str
    size_bytes: int
    created_at: float
    department: str = "unknown"
    logical_name: str = ""


class ArtifactRegistry:
    """Auto-discovers artifacts and maintains searchable metadata.

    The registry indexes all files under an :class:`ArtifactManager` root
    and caches their metadata.  Callers can look up entries by logical
    name, department, or path pattern without touching the filesystem.

    Args:
        artifact_manager: The manager whose root directory is scanned.
    """

    # Mapping from known directory prefixes to department names.
    _DIR_DEPT_MAP: dict[str, str] = {
        "01_planning": "planner",
        "02_requirements": "product",
        "03_architecture": "architecture",
        "04_engineering": "engineering",
        "05_quality": "quality",
        "06_delivery": "delivery",
    }

    def __init__(self, artifact_manager: ArtifactManager) -> None:
        self._manager = artifact_manager
        self._entries: dict[str, ArtifactEntry] = {}
        self._last_refresh: float = 0.0

    def refresh(self) -> None:
        """Scan the artifact root and rebuild the index.

        Existing entries are replaced entirely.  Call this after any
        department produces new artifacts.
        """
        entries: dict[str, ArtifactEntry] = {}
        now = time.time()

        for abs_path in self._manager.list_files():
            rel = str(abs_path.relative_to(self._manager.root)).replace("\\", "/")
            dept = self._infer_department(rel)
            stem = abs_path.stem
            logical = stem.replace("_", " ").strip().title()

            entries[rel] = ArtifactEntry(
                relative_path=rel,
                absolute_path=str(abs_path),
                size_bytes=abs_path.stat().st_size,
                created_at=now,
                department=dept,
                logical_name=logical,
            )

        self._entries = entries
        self._last_refresh = time.time()

    def lookup(self, relative_path: str) -> ArtifactEntry | None:
        """Return metadata for a specific artifact path.

        Args:
            relative_path: The artifact path relative to the root
                (e.g. ``"01_planning/execution_plan.md"``).

        Returns:
            The matching entry, or ``None`` if not found.
        """
        normalized = relative_path.replace("\\", "/")
        return self._entries.get(normalized)

    def lookup_logical(self, logical_name: str) -> list[ArtifactEntry]:
        """Look up artifacts by their logical name (case-insensitive).

        Args:
            logical_name: A human-friendly name (e.g. ``"Execution Plan"``).

        Returns:
            A list of matching entries (usually one).
        """
        ln = logical_name.lower()
        return [
            e for e in self._entries.values() if e.logical_name.lower() == ln
        ]

    def by_department(self, department: str) -> list[ArtifactEntry]:
        """Return all artifacts produced by a given department.

        Args:
            department: The department name (e.g. ``"engineering"``).

        Returns:
            A list of entries matching the department.
        """
        return [
            e
            for e in self._entries.values()
            if e.department == department
        ]

    def search(self, pattern: str) -> list[ArtifactEntry]:
        """Search artifact relative paths for a substring (case-insensitive).

        Args:
            pattern: A substring to search for in relative paths.

        Returns:
            A list of matching entries.
        """
        p = pattern.lower()
        return [
            e
            for e in self._entries.values()
            if p in e.relative_path.lower()
        ]

    @property
    def entries(self) -> dict[str, ArtifactEntry]:
        """Direct access to the internal path-to-entry mapping."""
        return dict(self._entries)

    @property
    def last_refresh(self) -> float:
        """Unix timestamp of the last :meth:`refresh` call."""
        return self._last_refresh

    def to_dict(self) -> dict[str, Any]:
        """Serialise the registry index for logging or persistence.

        Returns:
            A dict keyed by relative path with each value being a dict
            of entry fields.
        """
        return {
            rel: {
                "relative_path": e.relative_path,
                "absolute_path": e.absolute_path,
                "size_bytes": e.size_bytes,
                "created_at": e.created_at,
                "department": e.department,
                "logical_name": e.logical_name,
            }
            for rel, e in self._entries.items()
        }

    # ── helpers ─────────────────────────────────────────────────────

    def _infer_department(self, relative_path: str) -> str:
        """Infer the department name from the leading directory prefix."""
        parts = Path(relative_path).parts
        if parts:
            return self._DIR_DEPT_MAP.get(parts[0], "unknown")
        return "unknown"

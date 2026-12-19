from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from core.artifact_manager import ArtifactManager


@dataclass
class RecordEntry:
    """Execution record for a single department.

    Attributes:
        department: Name of the department.
        start_time: Unix timestamp when execution started.
        finish_time: Unix timestamp when execution finished
            (or ``None`` if still running).
        duration_ms: Elapsed wall-clock time in milliseconds.
        success: Whether the department completed without error.
        failure_reason: Error message if ``success`` is ``False``,
            otherwise an empty string.
    """

    department: str
    start_time: float = 0.0
    finish_time: float = 0.0
    duration_ms: float = 0.0
    success: bool = True
    failure_reason: str = ""


class ExecutionHistory:
    """Tracks department execution times, success, and failure reasons.

    Records are held in memory for the duration of a pipeline run and
    optionally persisted to ``artifacts/logs/`` via an
    :class:`ArtifactManager`.

    Args:
        artifact_manager: Manager used for optional log persistence.
            If ``None``, history remains in-memory only.
        enabled: When ``False``, all methods are no-ops.
    """

    def __init__(
        self,
        artifact_manager: ArtifactManager | None = None,
        enabled: bool = True,
    ) -> None:
        self._records: list[RecordEntry] = []
        self._current: RecordEntry | None = None
        self._manager = artifact_manager
        self._enabled = enabled

    def start_record(self, department: str) -> None:
        """Begin tracking execution for a department.

        Args:
            department: The name of the department starting execution.
        """
        if not self._enabled:
            return
        self._current = RecordEntry(
            department=department,
            start_time=time.time(),
        )

    def finish_record(self, success: bool, failure_reason: str = "") -> None:
        """Complete tracking for the current department.

        Args:
            success: ``True`` if the department completed successfully.
            failure_reason: Human-readable error description when
                ``success`` is ``False``.
        """
        if not self._enabled or self._current is None:
            return
        now = time.time()
        self._current.finish_time = now
        self._current.duration_ms = round((now - self._current.start_time) * 1000, 2)
        self._current.success = success
        self._current.failure_reason = failure_reason
        self._records.append(self._current)
        self._current = None

    @property
    def records(self) -> list[RecordEntry]:
        """Return a copy of all completed records."""
        return list(self._records)

    @property
    def current(self) -> RecordEntry | None:
        """Return the currently running record, or ``None``."""
        return self._current

    def to_dict(self) -> list[dict[str, Any]]:
        """Serialise all records as a list of dicts."""
        return [asdict(r) for r in self._records]

    def summary(self) -> dict[str, Any]:
        """Aggregate statistics across all completed records.

        Returns:
            A dict with ``total``, ``passed``, ``failed``, and
            ``total_duration_ms``.
        """
        if not self._records:
            return {"total": 0, "passed": 0, "failed": 0, "total_duration_ms": 0.0}

        passed = sum(1 for r in self._records if r.success)
        total_dur = sum(r.duration_ms for r in self._records)
        return {
            "total": len(self._records),
            "passed": passed,
            "failed": len(self._records) - passed,
            "total_duration_ms": round(total_dur, 2),
        }

    def persist(self) -> None:
        """Write all records to ``artifacts/logs/execution_history.json``.

        This is a no-op if no ``artifact_manager`` was provided.
        """
        if not self._enabled or self._manager is None:
            return
        payload = {
            "records": self.to_dict(),
            "summary": self.summary(),
        }
        content = json.dumps(payload, indent=2, default=str)
        self._manager.save("logs/execution_history.json", content)

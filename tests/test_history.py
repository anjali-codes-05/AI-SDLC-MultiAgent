"""Tests for the ExecutionHistory."""

from __future__ import annotations

import tempfile
from pathlib import Path

from core.artifact_manager import ArtifactManager
from core.history import ExecutionHistory


class TestExecutionHistory:
    def setup_method(self) -> None:
        self._tmp = Path(tempfile.mkdtemp())
        self._manager = ArtifactManager(self._tmp)

    def test_initial_state(self) -> None:
        h = ExecutionHistory()
        assert h.records == []
        assert h.current is None

    def test_start_and_finish_record(self) -> None:
        h = ExecutionHistory()
        h.start_record("planner")
        assert h.current is not None
        assert h.current.department == "planner"
        h.finish_record(success=True)
        assert h.current is None
        assert len(h.records) == 1
        assert h.records[0].success is True
        assert h.records[0].duration_ms >= 0

    def test_finish_with_failure(self) -> None:
        h = ExecutionHistory()
        h.start_record("engineering")
        h.finish_record(success=False, failure_reason="Timeout")
        assert h.records[0].success is False
        assert h.records[0].failure_reason == "Timeout"

    def test_disabled(self) -> None:
        h = ExecutionHistory(enabled=False)
        h.start_record("test")
        assert h.current is None
        h.finish_record(success=True)
        assert h.records == []

    def test_summary_empty(self) -> None:
        h = ExecutionHistory()
        assert h.summary() == {"total": 0, "passed": 0, "failed": 0, "total_duration_ms": 0.0}

    def test_summary(self) -> None:
        h = ExecutionHistory()
        h.start_record("a")
        h.finish_record(success=True)
        h.start_record("b")
        h.finish_record(success=False, failure_reason="err")
        s = h.summary()
        assert s["total"] == 2
        assert s["passed"] == 1
        assert s["failed"] == 1
        assert s["total_duration_ms"] >= 0

    def test_to_dict(self) -> None:
        h = ExecutionHistory()
        h.start_record("x")
        h.finish_record(success=True)
        d = h.to_dict()
        assert len(d) == 1
        assert d[0]["department"] == "x"

    def test_persist(self) -> None:
        h = ExecutionHistory(artifact_manager=self._manager, enabled=True)
        h.start_record("planner")
        h.finish_record(success=True)
        h.persist()
        assert self._manager.exists("logs/execution_history.json")

    def test_persist_disabled(self) -> None:
        h = ExecutionHistory(artifact_manager=self._manager, enabled=False)
        h.start_record("p")
        h.finish_record(success=True)
        h.persist()
        assert not self._manager.exists("logs/execution_history.json")

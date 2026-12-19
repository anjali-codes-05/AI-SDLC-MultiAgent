"""FastAPI backend server for the AI-SDLC dashboard.

This server reads the existing Python backend outputs
(artifacts, history, session, logs) and exposes them
as REST endpoints for the React frontend.

Usage:
    python -m uvicorn dashboard.api:app --reload --port 8000
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

# Reuse existing backend components
from core.artifact_manager import ArtifactManager
from core.artifact_registry import ArtifactRegistry

log = logging.getLogger(__name__)

app = FastAPI(
    title="AI-SDLC Dashboard API",
    description="REST API for the AI-SDLC-MultiAgent visualization dashboard",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ARTIFACTS_DIR = _PROJECT_ROOT / "artifacts"
_LOGS_DIR = _PROJECT_ROOT / "logs"

_manager = ArtifactManager(str(_ARTIFACTS_DIR))
_registry = ArtifactRegistry(_manager)

# ── helpers ───────────────────────────────────────────────────────────────────


def _read_json(rel_path: str) -> dict[str, Any] | list[Any] | None:
    """Read a JSON file from the artifacts directory and return parsed data."""
    try:
        raw = _manager.load(rel_path)
        return json.loads(raw)
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        return None


def _read_log_file(filename: str, max_lines: int = 500) -> str:
    """Read the last *max_lines* lines from a log file under logs/."""
    path = _LOGS_DIR / filename
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[-max_lines:])


def _list_artifact_files(prefix: str = "") -> list[dict[str, Any]]:
    """Return metadata for all artifact files, optionally filtered by prefix."""
    _registry.refresh()
    entries = _registry.entries.values()
    if prefix:
        entries = [e for e in entries if e.relative_path.startswith(prefix)]
    return [
        {
            "relative_path": e.relative_path,
            "absolute_path": e.absolute_path,
            "size_bytes": e.size_bytes,
            "department": e.department,
            "logical_name": e.logical_name,
        }
        for e in sorted(entries, key=lambda x: x.relative_path)
    ]


# ── endpoints ─────────────────────────────────────────────────────────────────


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ── Session / Project ─────────────────────────────────────────────────────────


@app.get("/api/session")
def get_session() -> dict[str, Any]:
    """Return the current session state."""
    data = _read_json("session.json")
    if data is None:
        raise HTTPException(status_code=404, detail="No active session")
    return data  # type: ignore[return-value]


@app.get("/api/project/summary")
def get_project_summary() -> dict[str, Any]:
    """Return a computed summary of the current project."""
    session = _read_json("session.json")
    history = _read_json("logs/execution_history.json")

    _registry.refresh()
    total_artifacts = len(_registry.entries)

    history_summary = history.get("summary", {}) if isinstance(history, dict) else {}

    if session and isinstance(session, dict):
        from core.project import ProjectStatus

        status = session.get("status", "created")
        stages = [s.value for s in ProjectStatus]
        try:
            idx = stages.index(status)
            total = len([s for s in stages if s not in ("completed", "failed")])
            completion = round((idx / max(total, 1)) * 100)
        except ValueError:
            completion = 0
    else:
        status = "unknown"
        completion = 0

    return {
        "project_name": session.get("project_name", "") if session else "",
        "project_idea": session.get("project_idea", "") if session else "",
        "status": status,
        "completion_pct": completion,
        "artifacts_count": total_artifacts,
        "steps_passed": history_summary.get("passed", 0),
        "steps_total": history_summary.get("total", 0),
        "total_duration_ms": history_summary.get("total_duration_ms", 0),
        "last_step": session.get("last_step", "") if session else "",
        "has_session": session is not None,
    }


# ── Artifacts ─────────────────────────────────────────────────────────────────


@app.get("/api/artifacts")
def list_artifacts(
    department: str = Query("", description="Filter by department"),
    search: str = Query("", description="Search in relative path"),
) -> list[dict[str, Any]]:
    """List all discovered artifacts, with optional filters."""
    _registry.refresh()
    entries = list(_registry.entries.values())

    if department:
        entries = [e for e in entries if e.department == department]
    if search:
        entries = [e for e in entries if search.lower() in e.relative_path.lower()]

    return [
        {
            "relative_path": e.relative_path,
            "absolute_path": e.absolute_path,
            "size_bytes": e.size_bytes,
            "department": e.department,
            "logical_name": e.logical_name,
        }
        for e in sorted(entries, key=lambda x: x.relative_path)
    ]


@app.get("/api/artifacts/content")
def get_artifact_content(
    path: str = Query(..., description="Relative path to the artifact"),
) -> PlainTextResponse:
    """Return the raw content of an artifact file."""
    try:
        content = _manager.load(path)
        return PlainTextResponse(content)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/artifacts/download")
def download_artifact(
    path: str = Query(..., description="Relative path to the artifact"),
) -> FileResponse:
    """Download an artifact file."""
    try:
        abs_path = _manager._resolve(path)
        if not abs_path.is_file():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(
            str(abs_path),
            filename=abs_path.name,
            media_type="application/octet-stream",
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ── Execution History ─────────────────────────────────────────────────────────


@app.get("/api/history")
def get_execution_history() -> dict[str, Any]:
    """Return the full execution history."""
    data = _read_json("logs/execution_history.json")
    if data is None:
        return {"records": [], "summary": {"total": 0, "passed": 0, "failed": 0, "total_duration_ms": 0}}
    return data  # type: ignore[return-value]


# ── Logs ──────────────────────────────────────────────────────────────────────


@app.get("/api/logs/execution")
def get_execution_log(max_lines: int = Query(200, description="Max lines")) -> PlainTextResponse:
    """Return the last N lines of execution.log."""
    return PlainTextResponse(_read_log_file("execution.log", max_lines))


@app.get("/api/logs/errors")
def get_error_log(max_lines: int = Query(200, description="Max lines")) -> PlainTextResponse:
    """Return the last N lines of errors.log."""
    return PlainTextResponse(_read_log_file("errors.log", max_lines))


# ── Settings ──────────────────────────────────────────────────────────────────


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    """Return the current configuration from .env and config/settings.yaml."""
    from core.config import Config

    try:
        config = Config.from_env()
        return {
            "model_name": config.model_name,
            "approval_required": config.approval_required,
            "max_retries": config.max_retries,
            "continue_on_error": config.continue_on_error,
            "history_enabled": config.history_enabled,
            "openrouter_base_url": config.openrouter_base_url,
        }
    except ValueError:
        return {"error": "Configuration not available"}


# ── Workflow Definition ───────────────────────────────────────────────────────


@app.get("/api/workflow")
def get_workflow() -> list[dict[str, Any]]:
    """Return the standard workflow step definitions with status."""
    from core.project import ProjectStatus

    session = _read_json("session.json")
    status = session.get("status", "") if isinstance(session, dict) else ""
    last_step = session.get("last_step", "") if isinstance(session, dict) else ""

    steps = [
        {"order": 1, "name": "Planner", "owner": "planner", "produces": "execution_plan.md"},
        {"order": 2, "name": "Product", "owner": "product", "produces": "prd.md"},
        {"order": 3, "name": "Architecture", "owner": "architecture", "produces": "architecture.md"},
        {"order": 4, "name": "Engineering", "owner": "engineering", "produces": "implementation.md"},
        {"order": 5, "name": "Quality", "owner": "quality", "produces": "test_plan.md"},
        {"order": 6, "name": "Delivery", "owner": "delivery", "produces": "README.md"},
    ]

    if not session:
        return [dict(s, status="pending") for s in steps]

    owner_order = {s["owner"]: s["order"] for s in steps}
    owner_status: dict[str, str] = {}

    history = _read_json("logs/execution_history.json")
    if isinstance(history, dict):
        for rec in history.get("records", []):
            dept = rec.get("department", "")
            if dept in owner_order:
                owner_status[dept] = "completed" if rec.get("success") else "failed"

    # Mark running / pending based on last_step
    found_last = False
    for step in steps:
        if step["owner"] in owner_status:
            step["status"] = owner_status[step["owner"]]
        elif not found_last:
            step["status"] = owner_status.get(step["owner"], "pending")
        else:
            step["status"] = "running" if last_step != step["owner"] else "pending"
        if step["owner"] == last_step:
            found_last = True
            if step["owner"] not in owner_status:
                step["status"] = "running"

    return steps


# ── Directory listing (for artifact tree browser) ─────────────────────────────


@app.get("/api/artifacts/tree")
def get_artifact_tree() -> list[dict[str, Any]]:
    """Return a tree structure of artifact directories and files."""
    _registry.refresh()
    tree: dict[str, Any] = {}

    for entry in _registry.entries.values():
        parts = entry.relative_path.split("/")
        node = tree
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                node.setdefault("_files", []).append(
                    {
                        "name": part,
                        "path": entry.relative_path,
                        "size_bytes": entry.size_bytes,
                        "logical_name": entry.logical_name,
                    }
                )
            else:
                if part not in node:
                    node[part] = {}
                node = node[part]

    def _fold(node: dict[str, Any], name: str = "") -> dict[str, Any]:
        children: list[dict[str, Any]] = []
        files: list[dict[str, Any]] = node.pop("_files", [])
        for key, val in node.items():
            if isinstance(val, dict):
                children.append(_fold(val, key))
        return {
            "name": name,
            "type": "directory",
            "children": sorted(children, key=lambda x: x["name"]),
            "files": sorted(files, key=lambda x: x["name"]),
        }

    return [_fold(tree, "artifacts")] if tree else []


# ── Serve built frontend (production) ─────────────────────────────────────────

_frontend_dist = _PROJECT_ROOT / "dashboard" / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("dashboard.api:app", host="0.0.0.0", port=8000, reload=True)

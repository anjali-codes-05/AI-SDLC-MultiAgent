"""AI-SDLC-MultiAgent v0.2 — CLI entry point.

Usage:
    python main.py run          Execute the SDLC pipeline
    python main.py status       Show current project status
    python main.py history      Show execution history
    python main.py artifacts    List produced artifacts
    python main.py clean        Remove all artifacts and logs
    python main.py resume       Resume an interrupted session
"""

from __future__ import annotations

import logging
import sys

import click

from cli.display import (
    console,
    print_artifacts_table,
    print_error,
    print_info,
    print_warning,
)
from cli.logging_setup import setup_logging, get_logger
from cli.pipeline import (
    build_default_workflow,
    build_services,
    build_orchestrator,
    run_pipeline,
)
from cli.session import (
    SessionState,
    save_session,
    load_session,
    clear_session,
)
from cli.validators import validate_environment, ValidationError
from core.config import Config
from core.project import Project, ProjectStatus
from core.workflow import Workflow, WorkflowStep

log = get_logger(__name__)


# ── Click group ──────────────────────────────────────────────────────────────


@click.group(
    help="AI-SDLC-MultiAgent — enterprise multi-agent SDLC pipeline.",
)
def cli() -> None:
    """AI-SDLC-MultiAgent CLI."""
    setup_logging()


# ── run ──────────────────────────────────────────────────────────────────────


@cli.command(help="Execute the full SDLC pipeline from user input.")
@click.option(
    "--idea",
    "-i",
    default="",
    help="Software idea (omit to be prompted interactively).",
)
@click.option(
    "--skip-validation",
    is_flag=True,
    default=False,
    help="Skip pre-flight environment validation.",
)
def run(idea: str, skip_validation: bool) -> None:
    """Execute the SDLC pipeline with progress display."""
    # ── Environment validation ────────────────────────────────────
    if not skip_validation:
        try:
            validate_environment()
        except ValidationError as exc:
            print_error(str(exc))
            sys.exit(1)

    # ── Config ────────────────────────────────────────────────────
    try:
        config = Config.from_env()
    except ValueError as exc:
        print_error(str(exc))
        sys.exit(1)

    # ── Get idea ──────────────────────────────────────────────────
    if not idea:
        idea = click.prompt("Enter your software idea").strip()
        if not idea:
            print_error("No idea provided.")
            sys.exit(1)

    # ── Services ──────────────────────────────────────────────────
    (
        artifact_manager,
        memory_manager,
        llm_service,
        artifact_registry,
        context_builder,
        history,
        router,
        tracker,
    ) = build_services(config)

    workflow = build_default_workflow()

    # Seed shared memory with initial context
    memory_manager.set("user_idea", idea)
    memory_manager.store_constraint("User-provided project idea", source="user")

    project_name = (idea[:37] + "...") if len(idea) > 40 else idea
    project = Project(name=project_name, idea=idea)

    # ── Execute ───────────────────────────────────────────────────
    result = run_pipeline(
        config=config,
        project=project,
        workflow=workflow,
        history=history,
        artifact_manager=artifact_manager,
        memory_manager=memory_manager,
        artifact_registry=artifact_registry,
        context_builder=context_builder,
        router=router,
        tracker=tracker,
    )

    log.info(
        "Pipeline finished: status=%s artifacts=%d",
        result.status.value,
        len(result.artifacts),
    )


# ── status ───────────────────────────────────────────────────────────────────


@cli.command(help="Show the current project status from the session file.")
def status() -> None:
    """Display the persisted session state."""
    from core.artifact_manager import ArtifactManager

    manager = ArtifactManager("artifacts")
    state = load_session(manager)
    if state is None:
        print_warning("No active session found. Run 'python main.py run' first.")
        return

    console.print(f"[bold]Project:[/]  {state.project_name or '(unnamed)'}")
    console.print(f"[bold]ID:[/]      {state.project_id}")
    console.print(f"[bold]Status:[/]  {state.status}")
    console.print(f"[bold]Last step:[/] {state.last_step or 'none'}")
    console.print(f"[bold]Artifacts:[/] {len(state.artifacts)}")
    if state.artifacts:
        for name, path in sorted(state.artifacts.items()):
            console.print(f"  {name}: {path}")


# ── history ──────────────────────────────────────────────────────────────────


@cli.command(help="Show execution history from the last pipeline run.")
def history() -> None:
    """Display execution history from the last run."""
    from core.artifact_manager import ArtifactManager
    from core.history import ExecutionHistory

    manager = ArtifactManager("artifacts")
    if not manager.exists("logs/execution_history.json"):
        print_warning("No execution history found.")
        return

    raw = manager.load("logs/execution_history.json")
    import json

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print_error(f"Corrupted history file: {exc}")
        return

    records = data.get("records", [])
    summary = data.get("summary", {})

    if not records:
        print_warning("History is empty.")
        return

    from rich.table import Table

    table = Table(title="Execution History")
    table.add_column("Department", style="cyan")
    table.add_column("Success", style="bold")
    table.add_column("Duration", style="dim")
    table.add_column("Failure Reason")

    for rec in records:
        success = (
            "[green]✔[/]" if rec.get("success") else "[red]✘[/]"
        )
        dur_ms = rec.get("duration_ms", 0)
        dur = f"{dur_ms:.0f}ms" if dur_ms < 1000 else f"{dur_ms / 1000:.1f}s"
        reason = rec.get("failure_reason", "")
        table.add_row(
            rec.get("department", "?"),
            success,
            dur,
            reason,
        )

    console.print(table)

    if summary:
        console.print(
            f"\nSummary: {summary.get('passed', 0)}/{summary.get('total', 0)} "
            f"steps passed ({summary.get('total_duration_ms', 0):.0f}ms total)"
        )


# ── artifacts ────────────────────────────────────────────────────────────────


@cli.command(help="List all discovered artifacts.")
@click.option(
    "--department",
    "-d",
    default="",
    help="Filter by department name (e.g. 'engineering').",
)
def artifacts(department: str) -> None:
    """List all artifacts produced by pipeline runs."""
    from core.artifact_manager import ArtifactManager
    from core.artifact_registry import ArtifactRegistry

    manager = ArtifactManager("artifacts")
    registry = ArtifactRegistry(manager)
    registry.refresh()

    if not registry.entries:
        print_warning("No artifacts found.")
        return

    entries = (
        registry.by_department(department) if department
        else list(registry.entries.values())
    )

    if not entries:
        print_warning(f"No artifacts for department '{department}'.")
        return

    from rich.table import Table

    table = Table(title=f"Artifacts{f' ({department})' if department else ''}")
    table.add_column("Path", style="dim")
    table.add_column("Size", style="cyan")
    table.add_column("Department")
    table.add_column("Logical Name")

    for entry in entries:
        table.add_row(
            entry.relative_path,
            _fmt_size(entry.size_bytes),
            entry.department,
            entry.logical_name,
        )

    console.print(table)


def _fmt_size(bytes_: int) -> str:
    """Format byte count as human-readable."""
    if bytes_ < 1024:
        return f"{bytes_}B"
    kb = bytes_ / 1024
    if kb < 1024:
        return f"{kb:.1f}KB"
    mb = kb / 1024
    return f"{mb:.1f}MB"


# ── clean ────────────────────────────────────────────────────────────────────


@cli.command(help="Remove all artifacts, logs, and session state.")
@click.confirmation_option(
    prompt="This will delete all artifacts and logs. Are you sure?"
)
def clean() -> None:
    """Remove the artifacts directory and all its contents."""
    import shutil
    from pathlib import Path

    targets = [
        Path("artifacts"),
        Path("logs"),
    ]
    for t in targets:
        if t.is_dir():
            shutil.rmtree(t)
            print_info(f"Removed '{t}/'")
        elif t.is_file():
            t.unlink()
            print_info(f"Removed '{t}'")

    print_info("Clean complete.")


# ── resume ───────────────────────────────────────────────────────────────────


@cli.command(help="Resume an interrupted pipeline from the last saved session.")
@click.option(
    "--skip-validation",
    is_flag=True,
    default=False,
    help="Skip pre-flight environment validation.",
)
def resume(skip_validation: bool) -> None:
    """Resume execution from the last saved session state."""
    if not skip_validation:
        try:
            validate_environment()
        except ValidationError as exc:
            print_error(str(exc))
            sys.exit(1)

    try:
        config = Config.from_env()
    except ValueError as exc:
        print_error(str(exc))
        sys.exit(1)

    from core.artifact_manager import ArtifactManager

    manager = ArtifactManager("artifacts")
    state = load_session(manager)
    if state is None:
        print_warning("No session found. Run 'python main.py run' first.")
        sys.exit(1)

    project = state.to_project()
    if project.status == ProjectStatus.FAILED:
        print_warning("Last session ended with failure. Resuming may re-run failed steps.")

    # Determine which steps to skip based on last completed step
    workflow = build_default_workflow()
    found = False
    for step in workflow.steps:
        if not found and step.name == state.last_step:
            found = True
        elif found:
            step = WorkflowStep(
                name=step.name,
                owner=step.owner,
                produces=step.produces,
                enabled=True,
            )

    (
        artifact_manager,
        memory_manager,
        llm_service,
        artifact_registry,
        context_builder,
        history,
        router,
        tracker,
    ) = build_services(config)

    # Restore memory from session
    if state.memory:
        for k, v in state.memory.items():
            memory_manager.set(k, v)

    print_info(
        f"Resuming from step '{state.last_step}' "
        f"(status: {state.status})"
    )

    result = run_pipeline(
        config=config,
        project=project,
        workflow=workflow,
        history=history,
        artifact_manager=artifact_manager,
        memory_manager=memory_manager,
        artifact_registry=artifact_registry,
        context_builder=context_builder,
        router=router,
        tracker=tracker,
    )

    log.info(
        "Resume finished: status=%s artifacts=%d",
        result.status.value,
        len(result.artifacts),
    )


# ── Entry point ──────────────────────────────────────────────────────────────


if __name__ == "__main__":
    cli()

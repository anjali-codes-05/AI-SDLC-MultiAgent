from __future__ import annotations

import time
from typing import Any

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from core.history import ExecutionHistory
from core.project import ProjectStatus


console = Console()


def make_progress_bar(total: int) -> Progress:
    """Return a configured :class:`Progress` instance.

    Shows a spinner, task description, percentage, bar, count, and
    elapsed time — usable as a context manager::

        with make_progress_bar(6) as progress:
            task = progress.add_task("Planning", total=6)
            ...
            progress.advance(task)
    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    )


def print_step_header(step_index: int, total: int, owner: str) -> None:
    """Print a styled header before a department executes."""
    console.print(
        f"\n[bold cyan][{step_index}/{total}][/] "
        f"[bold]{owner.title()}[/]"
    )


def print_step_result(
    success: bool, duration_ms: float, reason: str = ""
) -> None:
    """Print a styled result line after a department completes."""
    if success:
        icon = "[bold green]✔[/] Complete"
    else:
        icon = f"[bold red]✘ Failed[/]"
    elapsed = f"[dim]({_fmt_duration(duration_ms)})[/]"
    line = f"  {icon} {elapsed}"
    console.print(line)
    if reason:
        console.print(f"    [red]{reason}[/]")


def print_step_skipped(owner: str) -> None:
    """Print a styled line for a disabled step."""
    console.print(f"  [dim]{owner.title()} — disabled[/]")


def print_pipeline_result(
    status: ProjectStatus, summary: dict[str, Any]
) -> None:
    """Print a final summary table after the pipeline finishes."""
    table = Table(show_header=False, box=None)
    table.add_column("Key", style="bold")
    table.add_column("Value")

    status_str = status.value
    if status == ProjectStatus.FAILED:
        status_str = f"[red]{status_str}[/]"
    elif status in (
        ProjectStatus.COMPLETED,
        ProjectStatus.DELIVERY,
    ):
        status_str = f"[green]{status_str}[/]"

    table.add_row("Status", status_str)

    if summary.get("total", 0) > 0:
        passed = summary["passed"]
        failed = summary["failed"]
        total = summary["total"]
        dur = _fmt_duration(summary["total_duration_ms"])
        table.add_row("Steps", f"{passed}/{total} passed")
        if failed:
            table.add_row("Failed", f"[red]{failed}[/]")
        table.add_row("Duration", dur)

    console.print(table)


def print_artifacts_table(artifacts: dict[str, str]) -> None:
    """Print a table of artifacts."""
    if not artifacts:
        console.print("[yellow]No artifacts found.[/]")
        return
    table = Table(title="Artifacts")
    table.add_column("Name", style="cyan")
    table.add_column("Path", style="dim")
    for name, path in sorted(artifacts.items()):
        table.add_row(name, path)
    console.print(table)


def print_error(msg: str) -> None:
    """Print a styled error message."""
    console.print(f"[red]Error:[/] {msg}")


def print_warning(msg: str) -> None:
    """Print a styled warning message."""
    console.print(f"[yellow]Warning:[/] {msg}")


def print_info(msg: str) -> None:
    """Print a styled info message."""
    console.print(f"[cyan]{msg}[/]")


def _fmt_duration(ms: float) -> str:
    """Format milliseconds as a human-readable duration."""
    if ms < 1000:
        return f"{ms:.0f}ms"
    seconds = ms / 1000
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = seconds / 60
    return f"{int(minutes)}m {int(seconds % 60)}s"

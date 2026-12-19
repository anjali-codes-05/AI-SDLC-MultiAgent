from __future__ import annotations

import importlib
import importlib.util
import re
import sys
from pathlib import Path


class ValidationError(Exception):
    """Raised when an environment validation check fails."""


def validate_environment() -> None:
    """Run all pre-flight checks and raise on first failure.

    Checks:
    1. Python version (3.11+).
    2. Project directory structure.
    3. Required dependencies are importable.
    4. ``.env`` file exists with API key.

    Raises:
        ValidationError: Describing the first check that failed.
    """
    # ── Python version ────────────────────────────────────────────
    if sys.version_info < (3, 11):
        raise ValidationError(
            f"Python 3.11+ required, found {sys.version_info.major}."
            f"{sys.version_info.minor}"
        )

    # ── Directory structure ───────────────────────────────────────
    project_root = Path.cwd()
    required_dirs = [
        "core",
        "departments/planner",
        "departments/product",
        "departments/architecture",
        "departments/engineering",
        "departments/quality",
        "departments/delivery",
    ]
    missing_dirs = [d for d in required_dirs if not (project_root / d).is_dir()]
    if missing_dirs:
        raise ValidationError(
            "Missing required directories: " + ", ".join(missing_dirs)
        )

    # ── Dependencies ───────────────────────────────────────────────
    required_packages = [
        "openai",
        "dotenv",
        "yaml",
        "rich",
        "click",
    ]
    for pkg in required_packages:
        spec = importlib.util.find_spec(pkg.replace("-", "_"))
        if spec is None:
            raise ValidationError(
                f"Required package '{pkg}' is not installed. "
                f"Run: pip install -r requirements.txt"
            )

    # ── .env file ──────────────────────────────────────────────────
    env_path = project_root / ".env"
    if not env_path.is_file():
        raise ValidationError(
            ".env file not found. "
            "Copy .env.example to .env and set OPENROUTER_API_KEY."
        )

    content = env_path.read_text(encoding="utf-8")
    match = re.search(
        r"^OPENROUTER_API_KEY=(.+)$", content, re.MULTILINE
    )
    if not match or not match.group(1).strip():
        raise ValidationError(
            "OPENROUTER_API_KEY is missing or empty in .env."
        )

    key = match.group(1).strip()
    if key == "your-api-key-here":
        raise ValidationError(
            "OPENROUTER_API_KEY still contains the placeholder. "
            "Set your real API key in .env."
        )

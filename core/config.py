from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    """Immutable configuration loaded from environment variables.

    Configuration is loaded once via :meth:`from_env` and passed to
    components that need it (LLM clients, the orchestrator, etc.). The
    class uses ``python-dotenv`` to load a ``.env`` file if one exists,
    then reads from the environment.

    Attributes:
        openrouter_api_key:
            API key for the OpenRouter LLM gateway.
        openrouter_base_url:
            Base URL for the OpenRouter API.
        model_name:
            Name of the default LLM model to use for agent invocations.
        approval_required:
            Whether human approval gates are enabled (default ``True``).
        max_retries:
            Maximum number of retry attempts per department (default ``3``).
        continue_on_error:
            Whether the pipeline continues after a department failure
            (default ``False``).
        history_enabled:
            Whether execution history is recorded (default ``True``).
    """

    openrouter_api_key: str
    openrouter_base_url: str
    model_name: str
    approval_required: bool = True
    max_retries: int = 3
    continue_on_error: bool = False
    history_enabled: bool = True

    @classmethod
    def from_env(cls, dotenv_path: str | None = None) -> Config:
        """Load and validate configuration from environment variables.

        Calls ``load_dotenv`` before reading to pick up a ``.env`` file
        from the project root (or an explicit path if provided). Every
        required environment variable must be set or a ``ValueError`` is
        raised listing the missing keys.

        If a ``config/settings.yaml`` file exists next to ``.env``, it
        is loaded as a YAML overlay and any values there override the
        environment-variable defaults for the optional fields (approval,
        retries, etc.).  Environment variables still take precedence for
        the required fields (API key, base URL, model name).

        Optional boolean and integer fields fall back to sensible
        defaults when not set.

        Args:
            dotenv_path: Optional explicit path to a ``.env`` file.
                If ``None``, ``load_dotenv`` searches from the current
                working directory upward.

        Returns:
            A validated ``Config`` instance.

        Raises:
            ValueError: If any required environment variable is missing
                or empty.
        """
        load_dotenv(dotenv_path=dotenv_path)

        required = {
            "OPENROUTER_API_KEY": os.getenv("OPENROUTER_API_KEY"),
            "OPENROUTER_BASE_URL": os.getenv("OPENROUTER_BASE_URL"),
            "MODEL_NAME": os.getenv("MODEL_NAME"),
        }

        missing = [key for key, value in required.items() if not value]

        if missing:
            raise ValueError(
                "The following required environment variables are missing "
                f"or empty: {', '.join(missing)}. "
                "Ensure they are set in your .env file or environment."
            )

        def _bool_env(key: str, default: bool) -> bool:
            val = os.getenv(key)
            if val is None:
                return default
            return val.strip().lower() in ("1", "true", "yes")

        def _int_env(key: str, default: int) -> int:
            val = os.getenv(key)
            if val is None:
                return default
            try:
                return int(val.strip())
            except ValueError:
                return default

        # Load optional YAML overlay for non-sensitive settings.
        yaml_overrides: dict[str, object] = {}
        yaml_path = Path.cwd() / "config" / "settings.yaml"
        if yaml_path.is_file():
            try:
                import yaml as _yaml

                with yaml_path.open(encoding="utf-8") as fh:
                    raw = _yaml.safe_load(fh) or {}
                yaml_overrides = {k: v for k, v in raw.items() if v is not None}
            except Exception:  # pragma: no cover
                pass  # best-effort; fall through to env/defaults

        # Helper to read a value: env var > YAML > default
        def _resolve_bool(
            env_key: str, yaml_key: str, default: bool
        ) -> bool:
            env_val = os.getenv(env_key)
            if env_val is not None:
                return env_val.strip().lower() in ("1", "true", "yes")
            if yaml_key in yaml_overrides:
                val = yaml_overrides[yaml_key]
                if isinstance(val, bool):
                    return val
                if isinstance(val, str):
                    return val.strip().lower() in ("1", "true", "yes")
            return default

        def _resolve_int(
            env_key: str, yaml_key: str, default: int
        ) -> int:
            env_val = os.getenv(env_key)
            if env_val is not None:
                try:
                    return int(env_val.strip())
                except ValueError:
                    return default
            if yaml_key in yaml_overrides:
                val = yaml_overrides[yaml_key]
                if isinstance(val, int):
                    return val
            return default

        # Model name: env > YAML > required (already validated)
        model = required["MODEL_NAME"]
        if "model_name" in yaml_overrides and not os.getenv("MODEL_NAME"):
            model = str(yaml_overrides["model_name"])

        return cls(
            openrouter_api_key=required["OPENROUTER_API_KEY"],
            openrouter_base_url=required["OPENROUTER_BASE_URL"],
            model_name=model,
            approval_required=_resolve_bool(
                "APPROVAL_REQUIRED", "approval_required", True
            ),
            max_retries=_resolve_int("MAX_RETRIES", "max_retries", 3),
            continue_on_error=_resolve_bool(
                "CONTINUE_ON_ERROR", "continue_on_error", False
            ),
            history_enabled=_resolve_bool(
                "HISTORY_ENABLED", "history_enabled", True
            ),
        )

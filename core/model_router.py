from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class ModelRouter:
    """Resolves the provider and model for each department.

    Configuration is loaded from ``config/models.yaml``.  Each department
    maps to a ``(provider_name, model_name)`` pair.  The router also
    provides a fallback chain of providers to try when the primary fails.

    Usage:
        >>> router = ModelRouter()
        >>> provider, model = router.resolve("planner")
        >>> router.fallback_chain("openai")
        ["openrouter", "anthropic", "gemini", "ollama"]

    Args:
        config_path: Path to the YAML configuration file.
            Defaults to ``"config/models.yaml"``.
    """

    def __init__(self, config_path: str | Path = "config/models.yaml") -> None:
        self._config_path = Path(config_path)
        self._routing: dict[str, dict[str, str]] = {}
        self._providers_config: dict[str, dict[str, str]] = {}
        self._fallback: dict[str, Any] = {}
        self._load()

    # ── Public API ──────────────────────────────────────────────────────────

    def resolve(self, department: str) -> tuple[str, str]:
        """Return the ``(provider_name, model_name)`` for a department.

        Falls back to ``("openrouter", "")`` when the department is not
        explicitly configured.
        """
        entry = self._routing.get(department)
        if entry is None:
            return "openrouter", ""
        return entry.get("provider", "openrouter"), entry.get("model", "")

    def get_provider_config(self, provider_name: str) -> dict[str, str]:
        """Return the raw configuration dict for a provider.

        Environment variables referenced as ``${VAR_NAME}`` are resolved
        to their current values.
        """
        raw = self._providers_config.get(provider_name, {})
        return {k: self._resolve_env(v) for k, v in raw.items()}

    def available_providers(self) -> list[str]:
        """Return the list of provider names defined in the config."""
        return list(self._providers_config.keys())

    def fallback_chain(self, failed_provider: str | None = None) -> list[str]:
        """Return the ordered list of fallback providers.

        If *failed_provider* is given it is excluded from the chain so
        that the caller does not retry the same provider.
        """
        providers = list(self._fallback.get("providers", ["openrouter"]))
        if failed_provider and failed_provider in providers:
            providers.remove(failed_provider)
        return providers

    def is_fallback_enabled(self) -> bool:
        """Whether automatic fallback is enabled."""
        return bool(self._fallback.get("enabled", True))

    # ── Internal helpers ────────────────────────────────────────────────────

    def _load(self) -> None:
        if not self._config_path.is_file():
            self._routing = {}
            self._providers_config = {}
            self._fallback = {"enabled": True, "providers": ["openrouter"]}
            return

        import yaml

        with self._config_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}

        # ── Routing table ─────────────────────────────────────────
        routing = data.get("routing", {}) or {}
        self._routing = {
            dept: {
                "provider": (v or {}).get("provider", "openrouter"),
                "model": (v or {}).get("model", ""),
            }
            for dept, v in routing.items()
        }

        # ── Provider definitions ──────────────────────────────────
        providers = data.get("providers", {}) or {}
        self._providers_config = {
            k: dict(v) for k, v in providers.items() if isinstance(v, dict)
        }

        # ── Fallback config ───────────────────────────────────────
        fb = data.get("fallback", {}) or {}
        self._fallback = {
            "enabled": bool(fb.get("enabled", True)),
            "providers": list(fb.get("providers", ["openrouter"])),
        }

    @staticmethod
    def _resolve_env(value: str) -> str:
        """Replace ``${VAR_NAME}`` with the environment variable value."""
        if value.startswith("${") and value.endswith("}"):
            return os.getenv(value[2:-1], "")
        return value

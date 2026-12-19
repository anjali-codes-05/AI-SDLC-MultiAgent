from __future__ import annotations

import logging

from core.config import Config
from core.cost_tracker import CostTracker
from core.model_router import ModelRouter
from core.providers.registry import ProviderRegistry

log = logging.getLogger(__name__)


class MultiProviderLLMService:
    """Drop-in replacement for :class:`~core.llm.LLMService` with
    multi-provider routing, automatic fallback, and cost tracking.

    Each instance is bound to a single **department** so that
    :meth:`generate` transparently selects the correct provider and model
    based on ``config/models.yaml``.

    If the primary provider fails and fallback is enabled, the request is
    retried through alternative providers automatically — no user
    intervention required.

    Usage (same interface as ``LLMService``):
        >>> llm = MultiProviderLLMService(config, department="planner")
        >>> llm.generate(system_prompt="...", user_prompt="...")
        "Generated content..."

    Args:
        config: Application config (used for env-var fallback).
        department: The department this service instance serves.
        router: Shared :class:`ModelRouter` (created automatically).
        registry: Shared :class:`ProviderRegistry` (built automatically).
        tracker: Shared :class:`CostTracker` (created automatically).
    """

    def __init__(
        self,
        config: Config,
        department: str = "",
        router: ModelRouter | None = None,
        registry: ProviderRegistry | None = None,
        tracker: CostTracker | None = None,
    ) -> None:
        self._config = config
        self._department = department
        self._router = router or ModelRouter()
        self._registry = registry or self._build_registry()
        self._tracker = tracker or CostTracker()

    # ── Public API (matches LLMService.generate signature) ─────────────────

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Send a chat completion request using the department's configured
        provider and model.

        Args:
            system_prompt: System-level instruction.
            user_prompt: User message / task input.
            temperature: Sampling temperature (default ``0.2``).

        Returns:
            The generated text content.

        Raises:
            ValueError: If either prompt is empty.
            RuntimeError: If all providers in the fallback chain fail.
        """
        if not system_prompt.strip():
            raise ValueError("system_prompt must not be empty.")
        if not user_prompt.strip():
            raise ValueError("user_prompt must not be empty.")

        provider_name, model_name = self._router.resolve(self._department)

        # ── Build ordered attempt chain ────────────────────────────
        attempted: set[str] = set()
        chain = [provider_name]
        if self._router.is_fallback_enabled():
            chain.extend(
                p
                for p in self._router.fallback_chain(provider_name)
                if p != provider_name
            )

        last_error: Exception | None = None

        for prov_name in chain:
            if prov_name in attempted:
                continue
            attempted.add(prov_name)

            provider = self._registry.get(prov_name)

            try:
                response = provider.generate(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    model=model_name,
                    temperature=temperature,
                )
            except (KeyError, ImportError, RuntimeError, Exception) as exc:
                log.warning(
                    "[%s] provider '%s' failed: %s%s",
                    self._department,
                    prov_name,
                    exc,
                    "  Trying fallback..." if prov_name != chain[-1] else "",
                )
                last_error = exc
                continue

            # ── Success — record metrics ───────────────────────────
            self._tracker.record(self._department, response)
            return response.content

        # ── All providers exhausted ────────────────────────────────
        raise RuntimeError(
            f"[{self._department}] All {len(attempted)} provider(s) failed. "
            f"Attempted: {', '.join(sorted(attempted))}. "
            f"Last error: {last_error}"
        )

    # ── Internal helpers ────────────────────────────────────────────────────

    def _build_registry(self) -> ProviderRegistry:
        """Build and return a :class:`ProviderRegistry` with all providers
        defined in the model config."""
        from core.providers.openai_compat import OpenAICompatibleProvider
        from core.providers.anthropic_provider import AnthropicProvider
        from core.providers.gemini_provider import GeminiProvider

        registry = ProviderRegistry()

        for prov_name in self._router.available_providers():
            cfg = self._router.get_provider_config(prov_name)
            prov_type = cfg.get("type", "")

            if prov_type == "openai_compatible":
                api_key = cfg.get("api_key") or self._config.openrouter_api_key
                base_url = cfg.get("base_url") or self._config.openrouter_base_url
                registry.register(
                    prov_name,
                    OpenAICompatibleProvider(
                        api_key=api_key,
                        base_url=base_url,
                        provider_name=prov_name,
                    ),
                )

            elif prov_type == "anthropic":
                api_key = cfg.get("api_key", "")
                if api_key:
                    registry.register(
                        prov_name,
                        AnthropicProvider(api_key=api_key),
                    )

            elif prov_type == "gemini":
                api_key = cfg.get("api_key", "")
                if api_key:
                    registry.register(
                        prov_name,
                        GeminiProvider(api_key=api_key),
                    )

        return registry

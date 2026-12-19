from __future__ import annotations

from core.providers.base import LLMProvider


class ProviderRegistry:
    """Registry of available :class:`LLMProvider` instances.

    Providers are registered by name (e.g. ``"openai"``, ``"anthropic"``)
    and retrieved by the :class:`~core.model_router.ModelRouter` during
    execution.
    """

    def __init__(self) -> None:
        self._providers: dict[str, LLMProvider] = {}

    def register(self, name: str, provider: LLMProvider) -> None:
        """Register a provider under a name.

        Args:
            name: Provider identifier (e.g. ``"openai"``).
            provider: An :class:`LLMProvider` instance.
        """
        self._providers[name] = provider

    def get(self, name: str) -> LLMProvider:
        """Retrieve a provider by name.

        Args:
            name: Provider identifier.

        Returns:
            The registered :class:`LLMProvider`.

        Raises:
            KeyError: If no provider is registered under *name*.
        """
        provider = self._providers.get(name)
        if provider is None:
            raise KeyError(
                f"No provider registered: '{name}'. "
                f"Available: {list(self._providers)}."
            )
        return provider

    def available(self) -> list[str]:
        """Return the list of registered provider names."""
        return list(self._providers)

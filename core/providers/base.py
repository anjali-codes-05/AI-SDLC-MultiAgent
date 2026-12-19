from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """Standardised response from any LLM provider.

    Attributes:
        content: The generated text.
        model: Model name that produced the response.
        provider: Provider identifier (e.g. ``"openai"``, ``"anthropic"``).
        prompt_tokens: Number of tokens in the prompt.
        completion_tokens: Number of tokens in the completion.
        total_tokens: Total tokens (prompt + completion).
        latency_ms: Round-trip latency in milliseconds.
    """

    content: str = ""
    model: str = ""
    provider: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0


class LLMProvider(ABC):
    """Abstract interface for an LLM provider.

    Every provider implementation wraps a specific API/SDK and exposes a
    uniform :meth:`generate` method.  Departments never interact with
    providers directly — they go through :class:`MultiProviderLLMService`.
    """

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "",
        temperature: float = 0.2,
    ) -> LLMResponse:
        """Send a chat completion request and return a structured response.

        Args:
            system_prompt: System-level instruction.
            user_prompt: User message / task input.
            model: The model to use (provider-dependent identifier).
            temperature: Sampling temperature.

        Returns:
            An :class:`LLMResponse` with the generated content and metadata.

        Raises:
            RuntimeError: If the API request fails.
        """

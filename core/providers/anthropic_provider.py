from __future__ import annotations

import time

from core.providers.base import LLMProvider, LLMResponse


class AnthropicProvider(LLMProvider):
    """Provider wrapper for Anthropic's Claude API."""

    def __init__(self, api_key: str) -> None:
        try:
            import anthropic
        except ImportError:
            raise ImportError(
                "Anthropic SDK is not installed. "
                "Run: pip install anthropic"
            )
        self._client = anthropic.Anthropic(api_key=api_key)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "",
        temperature: float = 0.2,
    ) -> LLMResponse:
        start = time.time()

        try:
            response = self._client.messages.create(
                model=model,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                temperature=temperature,
            )
        except Exception as exc:
            raise RuntimeError(
                f"[anthropic] LLM request failed: {exc}"
            ) from exc

        latency_ms = (time.time() - start) * 1000

        content = ""
        if response.content:
            for block in response.content:
                if hasattr(block, "text"):
                    content += block.text

        usage = response.usage
        prompt_tokens = usage.input_tokens if usage else 0
        completion_tokens = usage.output_tokens if usage else 0

        return LLMResponse(
            content=content,
            model=model,
            provider="anthropic",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            latency_ms=latency_ms,
        )

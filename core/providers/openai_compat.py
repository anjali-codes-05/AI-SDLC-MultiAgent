from __future__ import annotations

import time

from openai import OpenAI, APIError

from core.providers.base import LLMProvider, LLMResponse


class OpenAICompatibleProvider(LLMProvider):
    """Provider wrapper for any OpenAI-compatible API.

    Covers OpenAI, OpenRouter, Ollama, and any other service that exposes
    an ``/v1/chat/completions`` endpoint compatible with the OpenAI SDK.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        provider_name: str = "openai",
    ) -> None:
        self._name = provider_name
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "",
        temperature: float = 0.2,
    ) -> LLMResponse:
        start = time.time()

        try:
            response = self._client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
        except APIError as exc:
            raise RuntimeError(
                f"[{self._name}] LLM request failed: {exc}"
            ) from exc

        latency_ms = (time.time() - start) * 1000
        choice = response.choices[0]
        usage = response.usage

        return LLMResponse(
            content=choice.message.content or "",
            model=model,
            provider=self._name,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
            latency_ms=latency_ms,
        )

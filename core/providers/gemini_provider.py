from __future__ import annotations

import time

from core.providers.base import LLMProvider, LLMResponse


class GeminiProvider(LLMProvider):
    """Provider wrapper for Google's Gemini API via the ``google-genai`` SDK."""

    def __init__(self, api_key: str) -> None:
        try:
            from google import genai
        except ImportError:
            raise ImportError(
                "Google GenAI SDK is not installed. "
                "Run: pip install google-genai"
            )
        self._client = genai.Client(api_key=api_key)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "",
        temperature: float = 0.2,
    ) -> LLMResponse:
        start = time.time()

        try:
            response = self._client.models.generate_content(
                model=model,
                contents=user_prompt,
                config={
                    "system_instruction": system_prompt,
                    "temperature": temperature,
                },
            )
        except Exception as exc:
            raise RuntimeError(
                f"[gemini] LLM request failed: {exc}"
            ) from exc

        latency_ms = (time.time() - start) * 1000

        content = response.text if hasattr(response, "text") else ""

        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = usage.prompt_token_count if usage else 0
        completion_tokens = usage.candidates_token_count if usage else 0
        total_tokens = usage.total_token_count if usage else 0

        return LLMResponse(
            content=content or "",
            model=model,
            provider="gemini",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
        )

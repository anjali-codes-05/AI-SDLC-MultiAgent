from __future__ import annotations

from openai import OpenAI, APIError

from core.config import Config


class LLMService:
    """Lightweight wrapper around the OpenAI-compatible API via OpenRouter.

    Encapsulates the LLM client initialisation and call pattern so that
    callers (agents, the orchestrator) never deal with the SDK directly.
    The service is stateless beyond the client instance — every
    :meth:`generate` call is an independent HTTP request.

    Args:
        config: A validated :class:`Config` instance providing the API key,
            base URL, and default model name.
    """

    def __init__(self, config: Config) -> None:
        self._model = config.model_name
        self._client = OpenAI(
            api_key=config.openrouter_api_key,
            base_url=config.openrouter_base_url,
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """Send a chat completion request and return the generated text.

        Args:
            system_prompt: The system-level instruction defining the
                agent's role, constraints, and output format.
            user_prompt: The user message containing the task or input
                artifact for the agent to process.
            temperature: Sampling temperature (default ``0.2``). Lower
                values produce more deterministic output.

        Returns:
            The content of the model's response as a plain string.

        Raises:
            ValueError: If either prompt is empty.
            APIError: If the API returns an error, times out, or cannot
                be reached.
        """
        if not system_prompt.strip():
            raise ValueError("system_prompt must not be empty.")
        if not user_prompt.strip():
            raise ValueError("user_prompt must not be empty.")

        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
        except APIError as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        return response.choices[0].message.content or ""

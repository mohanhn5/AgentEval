"""Gemini client construction for the AgentEval runner."""

from typing import Any

from google import genai

from agenteval.config import Settings, get_settings


class GeminiClient:
    """Small wrapper that constructs the official Google Gen AI client."""

    def __init__(self, settings: Settings | None = None) -> None:
        app_settings = settings or get_settings()
        if not app_settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is required to create a Gemini client."
            )
        self._client = genai.Client(api_key=app_settings.gemini_api_key)

    def generate_content(self, **kwargs: Any) -> Any:
        """Forward a content-generation request to the Gemini SDK."""

        return self._client.models.generate_content(**kwargs)


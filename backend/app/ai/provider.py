"""Modular LLM provider abstraction with Gemini API as the primary provider.

To add another provider (e.g., OpenAI, Anthropic, local Ollama), subclass
`LLMProvider` and wire it in `get_llm_provider()`. All API keys stay strictly
on the backend via environment variables.
"""

from abc import ABC, abstractmethod
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMUnavailableError(RuntimeError):
    """Raised when the configured LLM provider is missing credentials or fails."""


class LLMProvider(ABC):
    """Abstract interface for text generation providers."""

    name: str

    @property
    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required credentials are configured."""

    @abstractmethod
    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.2,
        max_output_tokens: int = 256,
    ) -> str:
        """Generate text from prompt + optional system instruction."""


class GeminiProvider(LLMProvider):
    """Google Gemini REST API provider (no heavy SDK dependency required)."""

    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout_seconds: float = 8.0) -> None:
        self._api_key = api_key.strip()
        self._model = model.strip() or "gemini-2.0-flash"
        self._timeout = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.2,
        max_output_tokens: int = 256,
    ) -> str:
        if not self.is_configured:
            raise LLMUnavailableError("GEMINI_API_KEY is not configured.")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent"
        )
        body: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens,
            },
        }
        if system_instruction:
            body["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    url,
                    params={"key": self._api_key},
                    json=body,
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning("Gemini API call failed: %s", exc)
            raise LLMUnavailableError(f"Gemini request failed: {exc}") from exc

        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMUnavailableError("Gemini returned no candidates.")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "".join(part.get("text", "") for part in parts).strip()
        if not text:
            raise LLMUnavailableError("Gemini returned empty text.")
        return text


def get_llm_provider() -> LLMProvider:
    """Return the configured modular LLM provider instance."""
    settings = get_settings()
    # Future providers can be added here via settings.ai_provider
    return GeminiProvider(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_seconds=settings.ai_timeout_seconds,
    )

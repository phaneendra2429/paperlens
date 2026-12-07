from typing import Optional

from .base import LLMProvider
from .mock_provider import MockLLMProvider
from .openai_provider import OpenAIProvider


def get_llm_provider(
    provider_mode: str = "auto",
    openai_api_key: Optional[str] = None,
    fast_model: str = "gpt-4o-mini",
    strong_model: str = "gpt-4o",
) -> LLMProvider:
    mode = (provider_mode or "auto").lower().strip()
    if mode == "openai":
        if not openai_api_key:
            raise ValueError("LLM_PROVIDER=openai requires OPENAI_API_KEY to be set.")
        return OpenAIProvider(
            api_key=openai_api_key,
            fast_model=fast_model,
            strong_model=strong_model,
        )
    if mode == "auto" and openai_api_key:
        return OpenAIProvider(
            api_key=openai_api_key,
            fast_model=fast_model,
            strong_model=strong_model,
        )
    return MockLLMProvider()

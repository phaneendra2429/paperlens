import re
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

from .base import LLMProvider, LLMUsage, ProviderMetadata

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(LLMProvider):
    """
    Deterministic, source-aware mock provider for keyless testing and offline demos.
    Actual grounding logic lives in the pipeline stages when provider == 'mock',
    using the real extracted ParsedPaper blocks and citations.
    """

    name = "mock"

    def __init__(self, model_name: str = "paperlens-mock-v1") -> None:
        self.model_name = model_name

    async def generate_structured(
        self,
        messages: List[Dict[str, str]],
        output_schema: Type[T],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[T, ProviderMetadata]:
        raise NotImplementedError(
            "Pipeline stages handle MockLLMProvider via deterministic source-grounded builders."
        )

    async def generate_text(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, ProviderMetadata]:
        user_msg = messages[-1]["content"] if messages else ""
        snippet = re.sub(r"\s+", " ", user_msg).strip()[:160]
        reply = (
            f"Based on the uploaded paper context ({snippet}...), "
            "the authors focus on clearly isolating the core mechanism and testing it "
            "against controlled baselines. Check the cited source passage in the PDF viewer."
        )
        return reply, ProviderMetadata(
            provider_name=self.name,
            model_name=self.model_name,
            usage=LLMUsage(prompt_tokens=120, completion_tokens=60, total_tokens=180),
        )

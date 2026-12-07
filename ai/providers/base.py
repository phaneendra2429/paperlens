from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0


@dataclass
class ProviderMetadata:
    provider_name: str
    model_name: str
    usage: LLMUsage = field(default_factory=LLMUsage)


class LLMProvider(ABC):
    """Provider-agnostic LLM adapter for PaperLens pipeline stages."""

    name: str = "base"

    @abstractmethod
    async def generate_structured(
        self,
        messages: List[Dict[str, str]],
        output_schema: Type[T],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[T, ProviderMetadata]:
        """Generate a strict Pydantic-validated structured output."""

    @abstractmethod
    async def generate_text(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, ProviderMetadata]:
        """Generate free-form text (e.g. tutor or micro-explanation)."""

    async def inspect_page(
        self,
        image_bytes: bytes,
        question: str,
        *,
        model: Optional[str] = None,
    ) -> tuple[str, ProviderMetadata]:
        """Optional vision fallback for scanned/figure-heavy pages."""
        return (
            "Page image inspection is unavailable in this provider mode.",
            ProviderMetadata(provider_name=self.name, model_name=model or "none"),
        )

import asyncio
import base64
import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

from .base import LLMProvider, LLMUsage, ProviderMetadata

T = TypeVar("T", bound=BaseModel)


def _estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    if "mini" in model:
        return round((prompt_tokens * 0.15 + completion_tokens * 0.60) / 1_000_000, 6)
    return round((prompt_tokens * 2.50 + completion_tokens * 10.00) / 1_000_000, 6)


class OpenAIProvider(LLMProvider):
    """Server-side OpenAI provider with strict JSON-schema outputs and bounded retries."""

    name = "openai"

    def __init__(
        self,
        api_key: str,
        fast_model: str = "gpt-4o-mini",
        strong_model: str = "gpt-4o",
        max_retries: int = 3,
        timeout_seconds: float = 90.0,
    ) -> None:
        self.api_key = api_key
        self.fast_model = fast_model
        self.strong_model = strong_model
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds

    def _pick_model(self, model: Optional[str], stage: str) -> str:
        if model:
            return model
        if stage in {"generate_section", "validate_claims", "plan_curriculum"}:
            return self.strong_model
        return self.fast_model

    async def _post_chat(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        def _do_request() -> Dict[str, Any]:
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=body,
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                return json.loads(resp.read().decode("utf-8"))

        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                return await asyncio.to_thread(_do_request)
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
                last_err = exc
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(1.5 * (2**attempt))
        raise RuntimeError(f"OpenAI API request failed after retries: {last_err}")

    async def generate_structured(
        self,
        messages: List[Dict[str, str]],
        output_schema: Type[T],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[T, ProviderMetadata]:
        chosen_model = self._pick_model(model, stage)
        schema = output_schema.model_json_schema()

        # Ask for JSON matching schema via response_format json_object + schema instruction
        schema_msg = {
            "role": "system",
            "content": (
                "Return ONLY valid JSON conforming strictly to this JSON Schema. "
                "Do not wrap in markdown code fences.\n"
                f"Schema: {json.dumps(schema)}"
            ),
        }
        payload = {
            "model": chosen_model,
            "messages": [schema_msg, *messages],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
        data = await self._post_chat(payload)
        content = data["choices"][0]["message"]["content"]
        parsed = output_schema.model_validate_json(content)

        usage_raw = data.get("usage", {})
        pt = int(usage_raw.get("prompt_tokens", 0))
        ct = int(usage_raw.get("completion_tokens", 0))
        meta = ProviderMetadata(
            provider_name=self.name,
            model_name=chosen_model,
            usage=LLMUsage(
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=pt + ct,
                estimated_cost_usd=_estimate_cost(chosen_model, pt, ct),
            ),
        )
        return parsed, meta

    async def generate_text(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        stage: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, ProviderMetadata]:
        chosen_model = self._pick_model(model, stage)
        payload = {
            "model": chosen_model,
            "messages": messages,
            "temperature": 0.3,
        }
        data = await self._post_chat(payload)
        content = data["choices"][0]["message"]["content"]
        usage_raw = data.get("usage", {})
        pt = int(usage_raw.get("prompt_tokens", 0))
        ct = int(usage_raw.get("completion_tokens", 0))
        meta = ProviderMetadata(
            provider_name=self.name,
            model_name=chosen_model,
            usage=LLMUsage(
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=pt + ct,
                estimated_cost_usd=_estimate_cost(chosen_model, pt, ct),
            ),
        )
        return content, meta

    async def inspect_page(
        self,
        image_bytes: bytes,
        question: str,
        *,
        model: Optional[str] = None,
    ) -> tuple[str, ProviderMetadata]:
        chosen_model = model or self.fast_model
        b64 = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "model": chosen_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"},
                        },
                    ],
                }
            ],
            "temperature": 0.1,
        }
        data = await self._post_chat(payload)
        content = data["choices"][0]["message"]["content"]
        usage_raw = data.get("usage", {})
        pt = int(usage_raw.get("prompt_tokens", 0))
        ct = int(usage_raw.get("completion_tokens", 0))
        meta = ProviderMetadata(
            provider_name=self.name,
            model_name=chosen_model,
            usage=LLMUsage(
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=pt + ct,
                estimated_cost_usd=_estimate_cost(chosen_model, pt, ct),
            ),
        )
        return content, meta

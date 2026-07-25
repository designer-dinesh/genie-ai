"""Anthropic Claude adapter."""
from __future__ import annotations

from typing import AsyncIterator

import anthropic
from anthropic import AsyncAnthropic, APIError

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class AnthropicModel(BaseAIModel):
    provider_name = "anthropic"

    def __init__(self, model_name: str, api_key: str) -> None:
        self.model_name = model_name
        self._client = AsyncAnthropic(api_key=api_key)

    async def generate(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> GenerationResult:
        cfg = self._default_config(config)
        try:
            kwargs: dict = dict(
                model=self.model_name,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                messages=[{"role": "user", "content": prompt}],
            )
            if cfg.system_prompt:
                kwargs["system"] = cfg.system_prompt

            response = await self._client.messages.create(**kwargs)
            text = "".join(
                block.text for block in response.content if hasattr(block, "text")
            )
            usage = response.usage
            return GenerationResult(
                content=text,
                model=self.model_name,
                provider=self.provider_name,
                prompt_tokens=usage.input_tokens,
                completion_tokens=usage.output_tokens,
                total_tokens=usage.input_tokens + usage.output_tokens,
                finish_reason=response.stop_reason or "stop",
            )
        except APIError as exc:
            raise ModelProviderError(f"Anthropic API error: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        try:
            kwargs: dict = dict(
                model=self.model_name,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                messages=[{"role": "user", "content": prompt}],
            )
            if cfg.system_prompt:
                kwargs["system"] = cfg.system_prompt

            async with self._client.messages.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    yield text
        except APIError as exc:
            raise ModelProviderError(f"Anthropic stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            await self._client.models.list()
            return True
        except Exception:
            return False

"""
NVIDIA NIM adapter — compatible with any OpenAI-compatible endpoint.
Also used for OpenAI-compatible local servers.
"""
from __future__ import annotations

from typing import AsyncIterator

from openai import AsyncOpenAI, APIError

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class NvidiaNIMModel(BaseAIModel):
    provider_name = "nvidia_nim"

    def __init__(self, model_name: str, api_key: str, base_url: str) -> None:
        self.model_name = model_name
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    def _messages(self, prompt: str, cfg: GenerationConfig) -> list[dict]:
        messages = []
        if cfg.system_prompt:
            messages.append({"role": "system", "content": cfg.system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    async def generate(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> GenerationResult:
        cfg = self._default_config(config)
        try:
            resp = await self._client.chat.completions.create(
                model=self.model_name,
                messages=self._messages(prompt, cfg),
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                max_tokens=cfg.max_tokens,
            )
            choice = resp.choices[0]
            usage = resp.usage
            return GenerationResult(
                content=choice.message.content or "",
                model=self.model_name,
                provider=self.provider_name,
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
                finish_reason=choice.finish_reason or "stop",
            )
        except APIError as exc:
            raise ModelProviderError(f"NVIDIA NIM API error: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        try:
            async with self._client.chat.completions.stream(
                model=self.model_name,
                messages=self._messages(prompt, cfg),
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                max_tokens=cfg.max_tokens,
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except APIError as exc:
            raise ModelProviderError(f"NVIDIA NIM stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            models = await self._client.models.list()
            return len(models.data) > 0
        except Exception:
            return False

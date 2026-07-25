"""Groq adapter (ultra-fast inference)."""
from __future__ import annotations

from typing import AsyncIterator

from groq import AsyncGroq, APIError

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class GroqModel(BaseAIModel):
    provider_name = "groq"

    def __init__(self, model_name: str, api_key: str) -> None:
        self.model_name = model_name
        self._client = AsyncGroq(api_key=api_key)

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
            raise ModelProviderError(f"Groq API error: {exc}") from exc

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
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        yield delta
        except APIError as exc:
            raise ModelProviderError(f"Groq stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            await self._client.models.list()
            return True
        except Exception:
            return False

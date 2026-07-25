"""Hugging Face Inference Providers adapter."""
from __future__ import annotations

from typing import AsyncIterator

from openai import APIError, AsyncOpenAI

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class HuggingFaceModel(BaseAIModel):
    provider_name = "huggingface"

    def __init__(self, model_name: str, api_key: str, base_url: str) -> None:
        if not api_key:
            raise ModelProviderError("Hugging Face API key is required for hosted models.")
        self.model_name = model_name
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    def _build_messages(self, prompt: str, cfg: GenerationConfig) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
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
                messages=self._build_messages(prompt, cfg),
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                max_tokens=cfg.max_tokens,
                stop=cfg.stop_sequences or None,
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
            raise ModelProviderError(f"Hugging Face API error: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        try:
            stream = await self._client.chat.completions.create(
                model=self.model_name,
                messages=self._build_messages(prompt, cfg),
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                max_tokens=cfg.max_tokens,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except APIError as exc:
            raise ModelProviderError(f"Hugging Face stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            await self._client.models.retrieve(self.model_name)
            return True
        except Exception:
            return False

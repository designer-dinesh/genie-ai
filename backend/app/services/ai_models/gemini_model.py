"""Google Gemini adapter."""
from __future__ import annotations

from typing import AsyncIterator, Any

import google.generativeai as genai
from google.api_core.exceptions import GoogleAPIError

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class GeminiModel(BaseAIModel):
    provider_name = "gemini"

    def __init__(self, model_name: str, api_key: str) -> None:
        self.model_name = model_name
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(model_name)

    def _generation_config(self, cfg: GenerationConfig) -> genai.types.GenerationConfig:
        return genai.types.GenerationConfig(
            temperature=cfg.temperature,
            top_p=cfg.top_p,
            max_output_tokens=cfg.max_tokens,
            stop_sequences=cfg.stop_sequences or None,
        )

    async def generate(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> GenerationResult:
        cfg = self._default_config(config)
        full_prompt = f"{cfg.system_prompt}\n\n{prompt}" if cfg.system_prompt else prompt
        try:
            response = await self._model.generate_content_async(
                full_prompt, generation_config=self._generation_config(cfg)
            )
            text = response.text or ""
            usage = response.usage_metadata
            return GenerationResult(
                content=text,
                model=self.model_name,
                provider=self.provider_name,
                prompt_tokens=usage.prompt_token_count if usage else 0,
                completion_tokens=usage.candidates_token_count if usage else 0,
                total_tokens=usage.total_token_count if usage else 0,
            )
        except GoogleAPIError as exc:
            raise ModelProviderError(f"Gemini API error: {exc}") from exc

    def generate_with_image(
        self, prompt: str, image: Any
    ) -> GenerationResult:
        try:
            response = self._model.generate_content(
                [image, prompt]
            )
            text = response.text or ""
            return GenerationResult(
                content=text,
                model=self.model_name,
                provider=self.provider_name,
            )
        except Exception as exc:
            raise ModelProviderError(f"Gemini Vision API error: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        full_prompt = f"{cfg.system_prompt}\n\n{prompt}" if cfg.system_prompt else prompt
        try:
            async for chunk in await self._model.generate_content_async(
                full_prompt,
                generation_config=self._generation_config(cfg),
                stream=True,
            ):
                if chunk.text:
                    yield chunk.text
        except GoogleAPIError as exc:
            raise ModelProviderError(f"Gemini stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            models = genai.list_models()
            return any(True for _ in models)
        except Exception:
            return False

"""OpenAI adapter (GPT-4o, GPT-4-turbo, etc.)"""
from __future__ import annotations

from typing import AsyncIterator, Any

from openai import AsyncOpenAI, APIError

from app.core.exceptions import ModelProviderError
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult


class OpenAIModel(BaseAIModel):
    provider_name = "openai"

    def __init__(self, model_name: str, api_key: str, base_url: str | None = None) -> None:
        self.model_name = model_name
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    def _build_messages(self, prompt: str, cfg: GenerationConfig) -> list[dict]:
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
            raise ModelProviderError(f"OpenAI API error: {exc}") from exc

    def generate_with_image(
        self, prompt: str, image: Any
    ) -> GenerationResult:
        import base64
        import io
        from openai import OpenAI
        
        try:
            # Convert PIL image to base64
            buffered = io.BytesIO()
            img_format = getattr(image, "format", "PNG") or "PNG"
            image.save(buffered, format=img_format)
            img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
            
            # Instantiate synchronous client with same settings
            sync_client = OpenAI(
                api_key=self._client.api_key,
                base_url=self._client.base_url,
            )
            
            resp = sync_client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/{img_format.lower()};base64,{img_str}"
                                }
                            }
                        ]
                    }
                ]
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
            )
        except Exception as exc:
            raise ModelProviderError(f"OpenAI Vision API error: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        try:
            async with self._client.chat.completions.stream(
                model=self.model_name,
                messages=self._build_messages(prompt, cfg),
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                max_tokens=cfg.max_tokens,
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except APIError as exc:
            raise ModelProviderError(f"OpenAI stream error: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            models = await self._client.models.list()
            return len(models.data) > 0
        except Exception:
            return False

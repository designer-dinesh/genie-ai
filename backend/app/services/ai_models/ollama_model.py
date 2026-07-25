"""
Ollama adapter — supports all local models:
Qwen3, DeepSeek-R1, Gemma 3, Mistral Small 3, Llama, Phi, etc.
"""
from __future__ import annotations

from typing import AsyncIterator

import httpx

from app.core.config import get_settings
from app.core.exceptions import ModelProviderError
from app.core.logging import get_logger
from app.services.ai_models.base import BaseAIModel, GenerationConfig, GenerationResult

logger = get_logger(__name__)
settings = get_settings()


class OllamaModel(BaseAIModel):
    provider_name = "ollama"

    def __init__(self, model_name: str, base_url: str | None = None) -> None:
        self.model_name = model_name
        self._base_url = str(base_url or settings.ollama_base_url).rstrip("/")
        self._client = httpx.AsyncClient(timeout=120.0)

    async def generate(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> GenerationResult:
        cfg = self._default_config(config)
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": cfg.temperature,
                "top_p": cfg.top_p,
                "num_predict": cfg.max_tokens,
            },
        }
        if cfg.system_prompt:
            payload["system"] = cfg.system_prompt

        try:
            response = await self._client.post(
                f"{self._base_url}/api/generate", json=payload
            )
            response.raise_for_status()
            data = response.json()
            return GenerationResult(
                content=data.get("response", ""),
                model=self.model_name,
                provider=self.provider_name,
                prompt_tokens=data.get("prompt_eval_count", 0),
                completion_tokens=data.get("eval_count", 0),
                total_tokens=data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
            )
        except httpx.HTTPStatusError as exc:
            raise ModelProviderError(f"Ollama HTTP error: {exc}") from exc
        except Exception as exc:
            raise ModelProviderError(f"Ollama request failed: {exc}") from exc

    async def stream(
        self, prompt: str, config: GenerationConfig | None = None
    ) -> AsyncIterator[str]:
        cfg = self._default_config(config)
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": cfg.temperature,
                "top_p": cfg.top_p,
                "num_predict": cfg.max_tokens,
            },
        }
        if cfg.system_prompt:
            payload["system"] = cfg.system_prompt

        try:
            async with self._client.stream(
                "POST", f"{self._base_url}/api/generate", json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        import json
                        chunk = json.loads(line)
                        token = chunk.get("response", "")
                        if token:
                            yield token
                        if chunk.get("done"):
                            break
        except Exception as exc:
            raise ModelProviderError(f"Ollama stream failed: {exc}") from exc

    async def health_check(self) -> bool:
        try:
            resp = await self._client.get(f"{self._base_url}/api/tags", timeout=5.0)
            return resp.status_code == 200
        except Exception:
            return False

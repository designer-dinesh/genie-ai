"""
Abstract base class for all AI model adapters.
Every provider must implement this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator, Any


@dataclass
class GenerationConfig:
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 4096
    system_prompt: str = ""
    stop_sequences: list[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    content: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = "stop"


class BaseAIModel(ABC):
    """
    Abstract AI model adapter.
    Implementations wrap a specific provider SDK.
    """

    provider_name: str = "base"
    model_name: str = "unknown"

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
    ) -> GenerationResult:
        """Generate a complete response for the given prompt."""
        ...

    @abstractmethod
    async def stream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
    ) -> AsyncIterator[str]:
        """Stream tokens for the given prompt."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if the model/provider is reachable."""
        ...

    def generate_with_image(
        self,
        prompt: str,
        image: Any,
    ) -> GenerationResult:
        """Generate a response for the given prompt and image (synchronously)."""
        raise NotImplementedError("Vision is not supported by this model.")

    def _default_config(self, config: GenerationConfig | None) -> GenerationConfig:
        return config if config is not None else GenerationConfig()

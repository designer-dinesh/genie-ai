"""
AI Model Factory — instantiates the correct adapter from a slot config.
"""
from __future__ import annotations

from app.core.config import get_settings
from app.core.exceptions import SlotConfigurationError
from app.models.customer_settings import CustomerSettings
from app.models.slot import Slot
from app.services.ai_models.base import BaseAIModel

settings = get_settings()


def _customer_key(customer_settings: CustomerSettings | None, field: str) -> str:
    if not customer_settings:
        return ""
    value = getattr(customer_settings, field, "")
    return value or ""


def create_model_from_slot(
    slot: Slot,
    customer_settings: CustomerSettings | None = None,
) -> BaseAIModel:
    """
    Return the appropriate BaseAIModel implementation for the given slot.
    API keys from the slot override the global settings.
    """
    provider = slot.model_provider.lower()
    model_name = slot.model_name
    api_key = slot.model_api_key or ""
    base_url = slot.model_base_url

    if provider == "ollama":
        from app.services.ai_models.ollama_model import OllamaModel
        return OllamaModel(
            model_name=model_name,
            base_url=base_url or str(settings.ollama_base_url),
        )

    if provider == "openai":
        from app.services.ai_models.openai_model import OpenAIModel
        return OpenAIModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "openai_api_key") or settings.openai_api_key,
            base_url=base_url,
        )

    if provider == "gemini":
        from app.services.ai_models.gemini_model import GeminiModel
        return GeminiModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "gemini_api_key") or settings.gemini_api_key,
        )

    if provider == "anthropic":
        from app.services.ai_models.anthropic_model import AnthropicModel
        return AnthropicModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "anthropic_api_key") or settings.anthropic_api_key,
        )

    if provider == "groq":
        from app.services.ai_models.groq_model import GroqModel
        return GroqModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "groq_api_key") or settings.groq_api_key,
        )

    if provider == "nvidia_nim":
        from app.services.ai_models.nvidia_nim_model import NvidiaNIMModel
        return NvidiaNIMModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "nvidia_nim_api_key") or settings.nvidia_nim_api_key,
            base_url=base_url or settings.nvidia_nim_base_url,
        )

    if provider in {"huggingface", "hf"}:
        from app.services.ai_models.huggingface_model import HuggingFaceModel
        return HuggingFaceModel(
            model_name=model_name,
            api_key=api_key or _customer_key(customer_settings, "huggingface_api_key") or settings.huggingface_api_key,
            base_url=base_url or settings.huggingface_base_url,
        )

    raise SlotConfigurationError(
        f"Unknown AI model provider '{provider}'. "
        "Supported: ollama, openai, gemini, anthropic, groq, nvidia_nim, huggingface"
    )


def get_default_vision_model() -> BaseAIModel:
    """Return the default vision model based on available API keys in settings."""
    if settings.gemini_api_key:
        from app.services.ai_models.gemini_model import GeminiModel
        return GeminiModel(
            model_name=settings.gemini_default_model,
            api_key=settings.gemini_api_key,
        )
    elif settings.openai_api_key:
        from app.services.ai_models.openai_model import OpenAIModel
        return OpenAIModel(
            model_name=settings.openai_default_model,
            api_key=settings.openai_api_key,
        )
    else:
        from app.services.ai_models.gemini_model import GeminiModel
        return GeminiModel(
            model_name=settings.gemini_default_model,
            api_key=settings.gemini_api_key,
        )


SUPPORTED_PROVIDERS: list[str] = [
    "ollama", "huggingface", "openai", "gemini", "anthropic", "groq", "nvidia_nim"
]

LOCAL_MODELS: list[str] = [
    "qwen3:8b", "qwen3:14b", "qwen3:32b",
    "deepseek-r1:8b", "deepseek-r1:14b", "deepseek-r1:32b",
    "gemma3:4b", "gemma3:12b", "gemma3:27b",
    "mistral-small3:latest",
    "llama3.3:70b", "llama3.2:3b", "llama3.2:1b",
    "phi4:14b", "phi4-mini:3.8b",
]

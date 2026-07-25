"""
Application configuration using Pydantic BaseSettings.
All values are read from environment variables / .env file.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────
    app_name: str = "Enterprise AI Platform"
    app_env: str = "development"
    app_debug: bool = False
    secret_key: str = Field(..., min_length=32)
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # ── Database ──────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://aiplatform:aiplatform_secret@localhost:5432/aiplatform"

    # ── Redis ─────────────────────────────────────────────
    redis_url: str = "redis://:redis_secret@localhost:6379/0"
    redis_password: str = "redis_secret"

    # ── Qdrant ────────────────────────────────────────────
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_api_key: str = ""
    qdrant_collection_prefix: str = "ai_platform"

    # ── Neo4j ─────────────────────────────────────────────
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "neo4j_secret"

    # ── Local AI (Ollama) ─────────────────────────────────
    ollama_base_url: AnyHttpUrl = "http://localhost:11434"  # type: ignore[assignment]
    ollama_default_model: str = "qwen3:8b"

    # ── OpenAI ────────────────────────────────────────────
    openai_api_key: str = ""
    openai_default_model: str = "gpt-4o"

    # ── Google Gemini ─────────────────────────────────────
    gemini_api_key: str = ""
    gemini_default_model: str = "gemini-2.0-flash"

    # ── Anthropic Claude ──────────────────────────────────
    anthropic_api_key: str = ""
    anthropic_default_model: str = "claude-sonnet-4-5"

    # ── Groq ──────────────────────────────────────────────
    groq_api_key: str = ""
    groq_default_model: str = "llama-3.3-70b-versatile"

    # ── NVIDIA NIM ────────────────────────────────────────
    nvidia_nim_api_key: str = ""
    nvidia_nim_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_nim_default_model: str = "nvidia/llama-3.1-nemotron-70b-instruct"

    # Hugging Face Inference Providers
    huggingface_api_key: str = ""
    huggingface_base_url: str = "https://router.huggingface.co/v1"
    huggingface_default_model: str = "meta-llama/Llama-3.1-8B-Instruct"

    # ── Tavily Web Search ─────────────────────────────────
    tavily_api_key: str = ""
    tavily_enabled: bool = True
    tavily_max_results: int = 10

    # ── Embeddings ────────────────────────────────────────
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    # ── Orchestrator ──────────────────────────────────────
    confidence_threshold: float = 0.7
    web_search_fallback_threshold: float = 0.5
    max_parallel_slots: int = 4
    orchestrator_timeout_seconds: int = 120

    # ── RAG Defaults ──────────────────────────────────────
    default_chunk_size: int = 1000
    default_chunk_overlap: int = 200
    default_top_k: int = 5
    default_top_p: float = 0.9
    default_temperature: float = 0.7
    default_max_tokens: int = 4096

    # ── File Upload ───────────────────────────────────────
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 100
    allowed_extensions: str = (
        "pdf,docx,xlsx,pptx,csv,txt,md,json,xml,"
        "py,java,c,cpp,h,hpp,js,ts,tsx,jsx,go,rs,rb,kt,swift,dart,sh,bat,ps1,yaml,yml,toml,dockerfile,ini,sql,"
        "png,jpg,jpeg,bmp,tiff,gif,webp,svg,"
        "mp3,wav,aac,flac,ogg,m4a"
    )

    # ── CORS ──────────────────────────────────────────────
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # ── Logging ───────────────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "json"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [origin.strip() for origin in v.split(",")]
        return v

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip() for ext in self.allowed_extensions.split(",")]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()  # type: ignore[call-arg]

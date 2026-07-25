"""
Pydantic schemas for Slot configuration.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SlotCreate(BaseModel):
    slot_number: int = Field(..., ge=1, le=4)
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    is_enabled: bool = True

    model_provider: str = "ollama"
    model_name: str = "qwen3:8b"
    model_api_key: str | None = None
    model_base_url: str | None = None

    rag_type: str = "hybrid"
    retrieval_strategy: str = "hybrid"

    top_k: int = Field(5, ge=1, le=50)
    chunk_size: int = Field(1000, ge=100, le=8000)
    chunk_overlap: int = Field(200, ge=0, le=1000)

    temperature: float = Field(0.7, ge=0.0, le=2.0)
    top_p: float = Field(0.9, ge=0.0, le=1.0)
    max_tokens: int = Field(4096, ge=128, le=32768)

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_store: str = "qdrant"
    vector_collection: str | None = None

    system_prompt: str = ""
    prompt_template: str = ""
    extra_config: dict = {}


class SlotUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_enabled: bool | None = None
    model_provider: str | None = None
    model_name: str | None = None
    model_api_key: str | None = None
    model_base_url: str | None = None
    rag_type: str | None = None
    retrieval_strategy: str | None = None
    top_k: int | None = Field(None, ge=1, le=50)
    chunk_size: int | None = Field(None, ge=100, le=8000)
    chunk_overlap: int | None = Field(None, ge=0, le=1000)
    temperature: float | None = Field(None, ge=0.0, le=2.0)
    top_p: float | None = Field(None, ge=0.0, le=1.0)
    max_tokens: int | None = Field(None, ge=128, le=32768)
    embedding_model: str | None = None
    vector_store: str | None = None
    vector_collection: str | None = None
    system_prompt: str | None = None
    prompt_template: str | None = None
    extra_config: dict | None = None


class SlotOut(BaseModel):
    id: str
    slot_number: int
    name: str
    description: str
    is_enabled: bool
    model_provider: str
    model_name: str
    model_base_url: str | None
    rag_type: str
    retrieval_strategy: str
    top_k: int
    chunk_size: int
    chunk_overlap: int
    temperature: float
    top_p: float
    max_tokens: int
    embedding_model: str
    vector_store: str
    vector_collection: str | None
    system_prompt: str
    prompt_template: str
    extra_config: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

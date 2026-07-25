"""
ORM model for AI processing Slots.
Each slot has one AI model, one RAG pipeline, and its own config.
"""
from __future__ import annotations

import uuid
from sqlalchemy import Boolean, Float, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Slot(Base):
    __tablename__ = "slots"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    slot_number: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # ── AI Model Configuration ─────────────────────────────
    model_provider: Mapped[str] = mapped_column(String(50), nullable=False, default="ollama")
    model_name: Mapped[str] = mapped_column(String(100), nullable=False, default="qwen3:8b")
    model_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)  # encrypted at rest
    model_base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # ── RAG Configuration ─────────────────────────────────
    rag_type: Mapped[str] = mapped_column(String(50), nullable=False, default="hybrid")
    retrieval_strategy: Mapped[str] = mapped_column(String(50), nullable=False, default="hybrid")

    # ── Retrieval Parameters ──────────────────────────────
    top_k: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    chunk_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    chunk_overlap: Mapped[int] = mapped_column(Integer, nullable=False, default=200)

    # ── LLM Parameters ────────────────────────────────────
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    top_p: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=4096)

    # ── Vector Store ──────────────────────────────────────
    embedding_model: Mapped[str] = mapped_column(
        String(200), nullable=False, default="sentence-transformers/all-MiniLM-L6-v2"
    )
    vector_store: Mapped[str] = mapped_column(String(50), nullable=False, default="qdrant")
    vector_collection: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # ── Prompt Template ───────────────────────────────────
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    prompt_template: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # ── Extra Config (JSON) ───────────────────────────────
    extra_config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    def __repr__(self) -> str:
        return f"<Slot #{self.slot_number} model={self.model_name} rag={self.rag_type}>"

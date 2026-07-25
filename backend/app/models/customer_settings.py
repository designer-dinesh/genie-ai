"""Per-customer API keys and storage connection settings."""
from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class CustomerSettings(Base):
    __tablename__ = "customer_settings"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    openai_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    gemini_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    anthropic_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    groq_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    nvidia_nim_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    huggingface_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tavily_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")

    qdrant_host: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    qdrant_port: Mapped[str] = mapped_column(String(16), nullable=False, default="")
    qdrant_api_key: Mapped[str] = mapped_column(Text, nullable=False, default="")

    neo4j_uri: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    neo4j_user: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    neo4j_password: Mapped[str] = mapped_column(Text, nullable=False, default="")

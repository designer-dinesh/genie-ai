"""
ORM model for Query History — stores every user query and its result.
"""
from __future__ import annotations

import uuid
from sqlalchemy import Float, ForeignKey, Integer, String, Text, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class QueryHistory(Base):
    __tablename__ = "query_histories"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # ── Request ───────────────────────────────────────────
    query: Mapped[str] = mapped_column(Text, nullable=False)
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    # ── Response ──────────────────────────────────────────
    final_answer: Mapped[str] = mapped_column(Text, nullable=False, default="")
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    reasoning_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    risk_analysis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    alternative_suggestions: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # ── Evidence ──────────────────────────────────────────
    evidence: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    document_references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    web_references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # ── Models Used ───────────────────────────────────────
    models_used: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    rag_architectures_used: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    slot_results: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # ── Metrics ───────────────────────────────────────────
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processing_time_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    web_search_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # ── Relationships ─────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="query_histories")  # noqa: F821

    def __repr__(self) -> str:
        return f"<QueryHistory id={self.id} confidence={self.confidence_score:.2f}>"

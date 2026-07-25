"""
Pydantic schemas for Query submission and response.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    content: str
    source: str
    source_type: str  # document | web | graph | database
    relevance_score: float = 0.0
    page_number: int | None = None
    url: str | None = None


class SlotResult(BaseModel):
    slot_number: int
    model_provider: str
    model_name: str
    rag_type: str
    answer: str
    confidence: float
    reasoning: str
    evidence: list[EvidenceItem]
    tokens_used: int
    latency_ms: int
    error: str | None = None


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=10000)
    session_id: str | None = None
    slot_ids: list[int] | None = None  # None = all enabled slots
    stream: bool = True
    include_web_search: bool | None = None  # None = use platform default


class QueryResponse(BaseModel):
    query_id: str
    query: str
    final_answer: str
    confidence_score: float
    reasoning_summary: str
    risk_analysis: str
    alternative_suggestions: list[str]
    evidence: list[EvidenceItem]
    document_references: list[str]
    web_references: list[str]
    models_used: list[str]
    rag_architectures_used: list[str]
    slot_results: list[SlotResult]
    web_search_triggered: bool
    total_tokens: int
    processing_time_ms: int
    timestamp: str


class StreamingChunk(BaseModel):
    event: str  # slot_start | slot_token | slot_done | merge_start | merge_done | error
    slot_number: int | None = None
    content: str = ""
    metadata: dict = {}

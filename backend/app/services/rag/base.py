"""
Abstract base for all RAG pipeline implementations.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.services.ai_models.base import BaseAIModel
from app.schemas.query import EvidenceItem


@dataclass
class RAGConfig:
    top_k: int = 5
    chunk_size: int = 1000
    chunk_overlap: int = 200
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 4096
    system_prompt: str = ""
    prompt_template: str = ""
    vector_collection: str = "default"
    extra: dict = field(default_factory=dict)


@dataclass
class RAGResult:
    answer: str
    confidence: float
    reasoning: str
    evidence: list[EvidenceItem] = field(default_factory=list)
    tokens_used: int = 0
    metadata: dict = field(default_factory=dict)


class BaseRAGPipeline(ABC):
    """
    Abstract RAG pipeline.
    Each implementation encapsulates a distinct retrieval + generation strategy.
    """

    rag_type: str = "base"

    def __init__(self, model: BaseAIModel, config: RAGConfig) -> None:
        self._model = model
        self._config = config

    @abstractmethod
    async def run(self, query: str) -> RAGResult:
        """Execute the full RAG pipeline for the given query."""
        ...

    def _build_prompt(self, query: str, context: str) -> str:
        if self._config.prompt_template:
            return self._config.prompt_template.format(
                query=query, context=context
            )
        return (
            f"Use the following context to answer the question accurately.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\n"
            f"Answer:"
        )

    def _estimate_confidence(self, answer: str, evidence: list[EvidenceItem]) -> float:
        """Heuristic confidence score based on answer length and evidence count."""
        if not answer or not evidence:
            return 0.1
        ev_score = min(len(evidence) / max(self._config.top_k, 1), 1.0)
        ans_score = min(len(answer) / 500, 1.0)
        avg_relevance = (
            sum(e.relevance_score for e in evidence) / len(evidence)
            if evidence else 0.0
        )
        return round((ev_score * 0.3 + ans_score * 0.2 + avg_relevance * 0.5), 3)

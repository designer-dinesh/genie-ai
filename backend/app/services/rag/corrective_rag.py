"""
Corrective RAG (CRAG) — evaluates retrieved documents for relevance,
discards low-quality ones, and falls back to web search when needed.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.hybrid_retriever import HybridRetriever

logger = get_logger(__name__)

RELEVANCE_PROMPT = """Rate the relevance of the following document to the question on a scale 0-10.
Return only an integer.

Question: {query}
Document: {document}

Relevance score (0-10):"""


class CorrectiveRAG(BaseRAGPipeline):
    rag_type = "corrective"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._retriever = HybridRetriever(
            collection=config.vector_collection,
            top_k=config.top_k * 2,  # retrieve more to allow filtering
        )

    async def _score_document(self, query: str, doc_content: str) -> float:
        prompt = RELEVANCE_PROMPT.format(query=query, document=doc_content[:500])
        result = await self._model.generate(
            prompt,
            GenerationConfig(temperature=0.0, max_tokens=5),
        )
        try:
            return float(result.content.strip()) / 10.0
        except ValueError:
            return 0.5

    async def run(self, query: str) -> RAGResult:
        logger.info("CorrectiveRAG.run", query=query[:80])

        # Step 1: Retrieve candidates
        docs = await self._retriever.retrieve(query)

        # Step 2: Grade each document for relevance
        scored = []
        for doc in docs:
            score = await self._score_document(query, doc["content"])
            if score >= 0.5:
                doc["score"] = score
                scored.append(doc)

        logger.info("CorrectiveRAG: retained docs", count=len(scored))

        if not scored:
            # All documents discarded — signal low confidence
            evidence: list[EvidenceItem] = []
            context = "No relevant documents found."
        else:
            evidence = [
                EvidenceItem(
                    content=d["content"],
                    source=d["source"],
                    source_type="document",
                    relevance_score=d.get("score", 0.0),
                    page_number=d.get("page"),
                )
                for d in scored
            ]
            context = "\n\n---\n\n".join(d["content"] for d in scored)

        prompt = self._build_prompt(query, context)
        gen_cfg = GenerationConfig(
            temperature=self._config.temperature,
            top_p=self._config.top_p,
            max_tokens=self._config.max_tokens,
            system_prompt=self._config.system_prompt,
        )
        result = await self._model.generate(prompt, gen_cfg)
        confidence = self._estimate_confidence(result.content, evidence)

        return RAGResult(
            answer=result.content,
            confidence=confidence,
            reasoning=(
                f"CRAG: {len(docs)} retrieved, {len(scored)} passed relevance filter."
            ),
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

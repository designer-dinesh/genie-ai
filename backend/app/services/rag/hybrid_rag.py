"""
Hybrid RAG — combines dense vector search (Qdrant) with sparse BM25 retrieval,
then reranks results before generation.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.hybrid_retriever import HybridRetriever

logger = get_logger(__name__)


class HybridRAG(BaseRAGPipeline):
    rag_type = "hybrid"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._retriever = HybridRetriever(
            collection=config.vector_collection,
            top_k=config.top_k,
            qdrant_config=config.extra.get("qdrant_config"),
        )

    async def run(self, query: str) -> RAGResult:
        logger.info("HybridRAG.run", query=query[:80])

        # Step 1: Retrieve from both dense and sparse indexes
        docs = await self._retriever.retrieve(query)

        # Step 2: Build context from top documents
        evidence = [
            EvidenceItem(
                content=d["content"],
                source=d["source"],
                source_type=d.get("source_type", "document"),
                relevance_score=d.get("score", 0.0),
                page_number=d.get("page"),
                url=d.get("url"),
            )
            for d in docs
        ]
        context = "\n\n---\n\n".join(d["content"] for d in docs[:self._config.top_k])

        # Step 3: Generate answer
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
            reasoning=f"Hybrid retrieval: {len(docs)} documents combined (dense + BM25).",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

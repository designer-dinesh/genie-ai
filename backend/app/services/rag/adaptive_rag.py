"""
Adaptive RAG — dynamically routes the query to the best retrieval strategy
(direct answer / vector-only / full hybrid / web-augmented) based on query complexity.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.hybrid_retriever import HybridRetriever
from app.services.retrieval.vector_retriever import VectorRetriever

logger = get_logger(__name__)

ROUTING_PROMPT = """Classify the following question into one of these categories:
- simple: factual, single-hop answer
- complex: multi-hop, requires reasoning
- knowledge: requires specific document retrieval

Return only the category name.

Question: {query}
Category:"""


class AdaptiveRAG(BaseRAGPipeline):
    rag_type = "adaptive"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._vector_retriever = VectorRetriever(
            collection=config.vector_collection, top_k=config.top_k
        )
        self._hybrid_retriever = HybridRetriever(
            collection=config.vector_collection, top_k=config.top_k
        )

    async def _classify_query(self, query: str) -> str:
        prompt = ROUTING_PROMPT.format(query=query)
        result = await self._model.generate(
            prompt, GenerationConfig(temperature=0.0, max_tokens=20)
        )
        category = result.content.strip().lower()
        if "simple" in category:
            return "simple"
        if "complex" in category:
            return "complex"
        return "knowledge"

    async def run(self, query: str) -> RAGResult:
        logger.info("AdaptiveRAG.run", query=query[:80])

        category = await self._classify_query(query)
        logger.info("AdaptiveRAG: routed", category=category)

        if category == "simple":
            # Direct generation without retrieval
            result = await self._model.generate(
                query,
                GenerationConfig(
                    temperature=self._config.temperature,
                    max_tokens=self._config.max_tokens,
                    system_prompt=self._config.system_prompt,
                ),
            )
            return RAGResult(
                answer=result.content,
                confidence=0.65,
                reasoning="Adaptive routing: simple query answered directly.",
                tokens_used=result.total_tokens,
            )

        if category == "complex":
            retriever = self._hybrid_retriever
        else:
            retriever = self._vector_retriever

        docs = await retriever.retrieve(query)
        evidence = [
            EvidenceItem(
                content=d["content"],
                source=d["source"],
                source_type="document",
                relevance_score=d.get("score", 0.0),
            )
            for d in docs
        ]
        context = "\n\n---\n\n".join(d["content"] for d in docs)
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
            reasoning=f"Adaptive routing: '{category}' query → {len(docs)} docs retrieved.",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

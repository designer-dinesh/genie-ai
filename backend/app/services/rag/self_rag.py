"""
Self-RAG — the model decides when to retrieve, what to retrieve,
then critiques its own generation for accuracy and relevance.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.vector_retriever import VectorRetriever

logger = get_logger(__name__)

RETRIEVE_DECISION_PROMPT = """Should I retrieve external documents to answer this question?
Answer YES or NO only.

Question: {query}
Decision:"""

CRITIQUE_PROMPT = """Evaluate the following answer for accuracy, completeness, and faithfulness to the context.
Score from 0.0 to 1.0.

Context: {context}
Question: {query}
Answer: {answer}

Score (0.0-1.0):"""


class SelfRAG(BaseRAGPipeline):
    rag_type = "self_rag"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._retriever = VectorRetriever(
            collection=config.vector_collection, top_k=config.top_k
        )

    async def _should_retrieve(self, query: str) -> bool:
        result = await self._model.generate(
            RETRIEVE_DECISION_PROMPT.format(query=query),
            GenerationConfig(temperature=0.0, max_tokens=5),
        )
        return "yes" in result.content.strip().lower()

    async def _critique(self, query: str, context: str, answer: str) -> float:
        result = await self._model.generate(
            CRITIQUE_PROMPT.format(context=context, query=query, answer=answer),
            GenerationConfig(temperature=0.0, max_tokens=10),
        )
        try:
            return float(result.content.strip())
        except ValueError:
            return 0.5

    async def run(self, query: str) -> RAGResult:
        logger.info("SelfRAG.run", query=query[:80])

        gen_cfg = GenerationConfig(
            temperature=self._config.temperature,
            top_p=self._config.top_p,
            max_tokens=self._config.max_tokens,
            system_prompt=self._config.system_prompt,
        )

        retrieve = await self._should_retrieve(query)
        evidence: list[EvidenceItem] = []
        context = ""

        if retrieve:
            docs = await self._retriever.retrieve(query)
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
        else:
            prompt = query

        result = await self._model.generate(prompt, gen_cfg)

        # Self-critique
        critique_score = await self._critique(query, context, result.content)
        logger.info("SelfRAG: critique score", score=critique_score)

        return RAGResult(
            answer=result.content,
            confidence=round(critique_score, 3),
            reasoning=(
                f"Self-RAG: retrieval={'yes' if retrieve else 'no'}, "
                f"self-critique score={critique_score:.2f}"
            ),
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

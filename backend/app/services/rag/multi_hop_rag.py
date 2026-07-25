"""
Multi-Hop RAG — decomposes the query into sub-questions, retrieves for each,
then synthesizes a final answer with chain-of-thought reasoning.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.vector_retriever import VectorRetriever

logger = get_logger(__name__)

DECOMPOSE_PROMPT = """Break down the following complex question into 2-4 simpler sub-questions.
Return only the sub-questions, one per line, numbered.

Question: {query}
Sub-questions:"""

SYNTHESIZE_PROMPT = """Given the following question, sub-answers, and supporting evidence,
provide a comprehensive final answer with chain-of-thought reasoning.

Original Question: {query}

Sub-questions and Answers:
{sub_answers}

Evidence:
{context}

Final Answer:"""


class MultiHopRAG(BaseRAGPipeline):
    rag_type = "multi_hop"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._retriever = VectorRetriever(
            collection=config.vector_collection, top_k=config.top_k
        )

    async def _decompose(self, query: str) -> list[str]:
        result = await self._model.generate(
            DECOMPOSE_PROMPT.format(query=query),
            GenerationConfig(temperature=0.3, max_tokens=300),
        )
        lines = [
            line.strip().lstrip("0123456789.-) ")
            for line in result.content.strip().splitlines()
            if line.strip()
        ]
        return lines[:4] if lines else [query]

    async def run(self, query: str) -> RAGResult:
        logger.info("MultiHopRAG.run", query=query[:80])

        sub_questions = await self._decompose(query)
        logger.info("MultiHopRAG: sub-questions", count=len(sub_questions))

        all_evidence: list[EvidenceItem] = []
        sub_answers_text = ""
        total_tokens = 0

        for i, sub_q in enumerate(sub_questions, 1):
            docs = await self._retriever.retrieve(sub_q)
            context = "\n\n".join(d["content"] for d in docs)

            for d in docs:
                ev = EvidenceItem(
                    content=d["content"],
                    source=d["source"],
                    source_type="document",
                    relevance_score=d.get("score", 0.0),
                )
                if not any(e.content == ev.content for e in all_evidence):
                    all_evidence.append(ev)

            sub_result = await self._model.generate(
                self._build_prompt(sub_q, context),
                GenerationConfig(
                    temperature=self._config.temperature,
                    max_tokens=512,
                    system_prompt=self._config.system_prompt,
                ),
            )
            sub_answers_text += f"{i}. Q: {sub_q}\n   A: {sub_result.content}\n\n"
            total_tokens += sub_result.total_tokens

        full_context = "\n\n".join(e.content for e in all_evidence[:self._config.top_k])
        synth_prompt = SYNTHESIZE_PROMPT.format(
            query=query, sub_answers=sub_answers_text, context=full_context
        )
        final = await self._model.generate(
            synth_prompt,
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        total_tokens += final.total_tokens
        confidence = self._estimate_confidence(final.content, all_evidence)

        return RAGResult(
            answer=final.content,
            confidence=confidence,
            reasoning=(
                f"Multi-Hop RAG: decomposed into {len(sub_questions)} sub-questions, "
                f"retrieved {len(all_evidence)} unique documents."
            ),
            evidence=all_evidence,
            tokens_used=total_tokens,
        )

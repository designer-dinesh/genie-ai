"""
Remaining RAG pipelines: Hierarchical, SQL, Multi-Source, Web, Multimodal.
"""
from __future__ import annotations

import asyncio

from sqlalchemy import text as sa_text

from app.core.logging import get_logger
from app.db.session import AsyncSessionLocal
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.hybrid_retriever import HybridRetriever
from app.services.retrieval.vector_retriever import VectorRetriever
from app.services.web_search.tavily_search import TavilySearchService

logger = get_logger(__name__)


class HierarchicalRAG(BaseRAGPipeline):
    """Two-stage retrieval: coarse document-level then fine chunk-level."""
    rag_type = "hierarchical"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._coarse = VectorRetriever(collection=config.vector_collection, top_k=3)
        self._fine = VectorRetriever(collection=config.vector_collection, top_k=config.top_k)

    async def run(self, query: str) -> RAGResult:
        logger.info("HierarchicalRAG.run", query=query[:80])
        coarse_docs = await self._coarse.retrieve(query)
        top_source = coarse_docs[0]["source"] if coarse_docs else ""
        refined_query = f"source:{top_source} {query}" if top_source else query
        fine_docs = await self._fine.retrieve(refined_query)
        evidence = [
            EvidenceItem(
                content=d["content"], source=d["source"],
                source_type="document", relevance_score=d.get("score", 0.0),
            )
            for d in fine_docs
        ]
        context = "\n\n---\n\n".join(d["content"] for d in fine_docs)
        result = await self._model.generate(
            self._build_prompt(query, context),
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        return RAGResult(
            answer=result.content,
            confidence=self._estimate_confidence(result.content, evidence),
            reasoning=f"Hierarchical RAG: coarse={len(coarse_docs)}, fine={len(fine_docs)} docs.",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )


# ─── SQL RAG ──────────────────────────────────────────────────────────────────

SQL_GEN_PROMPT = """Generate a safe read-only SQL SELECT query for the following question.
Return only the SQL, no explanation. Use parameterized queries only.

Question: {query}
SQL:"""


class SQLRAG(BaseRAGPipeline):
    """Generates SQL from natural language, executes it, then answers from results."""
    rag_type = "sql"

    async def run(self, query: str) -> RAGResult:
        logger.info("SQLRAG.run", query=query[:80])
        sql_result = await self._model.generate(
            SQL_GEN_PROMPT.format(query=query),
            GenerationConfig(temperature=0.0, max_tokens=300),
        )
        generated_sql = sql_result.content.strip().strip("```sql").strip("```").strip()

        rows_text = ""
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(sa_text(generated_sql))
                rows = result.fetchmany(50)
                rows_text = "\n".join(str(row) for row in rows)
        except Exception as exc:
            rows_text = f"SQL execution error: {exc}"

        context = f"SQL: {generated_sql}\n\nResults:\n{rows_text}"
        answer_result = await self._model.generate(
            self._build_prompt(query, context),
            GenerationConfig(
                temperature=self._config.temperature,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        evidence = [EvidenceItem(
            content=rows_text, source="database_query",
            source_type="database", relevance_score=0.8,
        )]
        return RAGResult(
            answer=answer_result.content,
            confidence=self._estimate_confidence(answer_result.content, evidence),
            reasoning=f"SQL RAG: generated SQL query → {len(rows_text.splitlines())} rows.",
            evidence=evidence,
            tokens_used=sql_result.total_tokens + answer_result.total_tokens,
        )


# ─── Multi-Source RAG ─────────────────────────────────────────────────────────


class MultiSourceRAG(BaseRAGPipeline):
    """Retrieves from multiple collections and merges results."""
    rag_type = "multi_source"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        collections = config.extra.get(
            "collections", [config.vector_collection or "default"]
        )
        qdrant_cfg = config.extra.get("qdrant_config")
        self._retrievers = [
            HybridRetriever(collection=c, top_k=config.top_k, qdrant_config=qdrant_cfg)
            for c in collections
        ]

    async def run(self, query: str) -> RAGResult:
        logger.info("MultiSourceRAG.run", query=query[:80])
        all_docs: list[dict] = []
        tasks = [r.retrieve(query) for r in self._retrievers]
        results_per_source = await asyncio.gather(*tasks, return_exceptions=True)
        for docs in results_per_source:
            if isinstance(docs, list):
                all_docs.extend(docs)
        all_docs.sort(key=lambda d: d.get("score", 0.0), reverse=True)
        top = all_docs[:self._config.top_k]
        evidence = [
            EvidenceItem(
                content=d["content"], source=d["source"],
                source_type="document", relevance_score=d.get("score", 0.0),
            )
            for d in top
        ]
        context = "\n\n---\n\n".join(d["content"] for d in top)
        result = await self._model.generate(
            self._build_prompt(query, context),
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        return RAGResult(
            answer=result.content,
            confidence=self._estimate_confidence(result.content, evidence),
            reasoning=f"Multi-Source RAG: {len(self._retrievers)} sources, {len(top)} top docs.",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )


# ─── Web RAG ──────────────────────────────────────────────────────────────────


class WebRAG(BaseRAGPipeline):
    """Always uses live web search as the primary retrieval source."""
    rag_type = "web"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._search = TavilySearchService()

    async def run(self, query: str) -> RAGResult:
        logger.info("WebRAG.run", query=query[:80])
        web_results = await self._search.search(query, max_results=self._config.top_k)
        evidence = [
            EvidenceItem(
                content=r.get("content", ""),
                source=r.get("url", ""),
                source_type="web",
                relevance_score=r.get("score", 0.7),
                url=r.get("url"),
            )
            for r in web_results
        ]
        context = "\n\n---\n\n".join(r.get("content", "") for r in web_results)
        result = await self._model.generate(
            self._build_prompt(query, context),
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        return RAGResult(
            answer=result.content,
            confidence=self._estimate_confidence(result.content, evidence),
            reasoning=f"Web RAG: {len(web_results)} live web results.",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )


# ─── Multimodal RAG ───────────────────────────────────────────────────────────

class MultimodalRAG(BaseRAGPipeline):
    """Placeholder for multimodal retrieval (images, charts, tables)."""
    rag_type = "multimodal"

    async def run(self, query: str) -> RAGResult:
        logger.info("MultimodalRAG.run", query=query[:80])
        retriever = HybridRetriever(
            collection=self._config.vector_collection, top_k=self._config.top_k,
            qdrant_config=self._config.extra.get("qdrant_config"),
        )
        docs = await retriever.retrieve(query)
        evidence = [
            EvidenceItem(
                content=d["content"], source=d["source"],
                source_type=d.get("source_type", "document"),
                relevance_score=d.get("score", 0.0),
            )
            for d in docs
        ]
        context = "\n\n---\n\n".join(d["content"] for d in docs)
        result = await self._model.generate(
            self._build_prompt(query, context),
            GenerationConfig(
                temperature=self._config.temperature,
                top_p=self._config.top_p,
                max_tokens=self._config.max_tokens,
                system_prompt=self._config.system_prompt,
            ),
        )
        return RAGResult(
            answer=result.content,
            confidence=self._estimate_confidence(result.content, evidence),
            reasoning=f"Multimodal RAG: {len(docs)} docs (text+image metadata).",
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

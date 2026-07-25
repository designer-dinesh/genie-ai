"""
Graph RAG — builds and queries a knowledge graph stored in Neo4j
to find entity relationships beyond keyword or vector similarity.
"""
from __future__ import annotations

from neo4j import AsyncGraphDatabase

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.query import EvidenceItem
from app.services.ai_models.base import GenerationConfig
from app.services.rag.base import BaseRAGPipeline, RAGConfig, RAGResult
from app.services.retrieval.vector_retriever import VectorRetriever

logger = get_logger(__name__)
settings = get_settings()

ENTITY_EXTRACT_PROMPT = """Extract the key named entities (people, organizations, concepts, products)
from the following question. Return them as a comma-separated list.

Question: {query}
Entities:"""

CYPHER_QUERY = """
MATCH (e:Entity)-[r]-(related:Entity)
WHERE toLower(e.name) CONTAINS toLower($entity)
RETURN e.name AS entity, type(r) AS relationship, related.name AS related,
       related.description AS description
LIMIT 20
"""


class GraphRAG(BaseRAGPipeline):
    rag_type = "graph"

    def __init__(self, model, config: RAGConfig) -> None:
        super().__init__(model, config)
        self._driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        self._vector_retriever = VectorRetriever(
            collection=config.vector_collection, top_k=config.top_k,
            qdrant_config=config.extra.get("qdrant_config"),
        )

    async def close(self) -> None:
        await self._driver.close()

    async def _extract_entities(self, query: str) -> list[str]:
        result = await self._model.generate(
            ENTITY_EXTRACT_PROMPT.format(query=query),
            GenerationConfig(temperature=0.0, max_tokens=100),
        )
        return [e.strip() for e in result.content.split(",") if e.strip()]

    async def _query_graph(self, entity: str) -> list[dict]:
        try:
            async with self._driver.session() as session:
                result = await session.run(CYPHER_QUERY, entity=entity)
                return [dict(record) async for record in result]
        except Exception as exc:
            logger.warning("GraphRAG: Neo4j query failed", entity=entity, error=str(exc))
            return []

    async def run(self, query: str) -> RAGResult:
        logger.info("GraphRAG.run", query=query[:80])

        try:
            return await self._run_internal(query)
        finally:
            await self.close()

    async def _run_internal(self, query: str) -> RAGResult:
        entities = await self._extract_entities(query)
        logger.info("GraphRAG: entities", entities=entities)

        graph_facts: list[str] = []
        for entity in entities[:3]:
            records = await self._query_graph(entity)
            for r in records:
                fact = (
                    f"{r.get('entity')} --[{r.get('relationship')}]--> "
                    f"{r.get('related')}: {r.get('description', '')}"
                )
                graph_facts.append(fact)

        # Combine graph facts with vector retrieval
        docs = await self._vector_retriever.retrieve(query)
        evidence: list[EvidenceItem] = [
            EvidenceItem(
                content=d["content"],
                source=d["source"],
                source_type="document",
                relevance_score=d.get("score", 0.0),
            )
            for d in docs
        ]
        if graph_facts:
            evidence.insert(
                0,
                EvidenceItem(
                    content="\n".join(graph_facts),
                    source="neo4j_knowledge_graph",
                    source_type="graph",
                    relevance_score=0.9,
                ),
            )

        context_parts = ["\n".join(graph_facts)] + [d["content"] for d in docs]
        context = "\n\n---\n\n".join(context_parts)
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
                f"Graph RAG: {len(entities)} entities → {len(graph_facts)} graph facts "
                f"+ {len(docs)} vector docs."
            ),
            evidence=evidence,
            tokens_used=result.total_tokens,
        )

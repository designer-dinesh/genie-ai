"""
Vector retriever using Qdrant for dense semantic search.
"""
from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import NamedVector, ScoredPoint

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _get_qdrant_client(config: dict | None = None) -> AsyncQdrantClient:
    cfg = config or {}
    kwargs: dict = {
        "host": cfg.get("qdrant_host") or settings.qdrant_host,
        "port": int(cfg.get("qdrant_port") or settings.qdrant_port),
    }
    api_key = cfg.get("qdrant_api_key") or settings.qdrant_api_key
    if api_key:
        kwargs["api_key"] = api_key
    return AsyncQdrantClient(**kwargs)


class VectorRetriever:
    def __init__(
        self, collection: str, top_k: int = 5, qdrant_config: dict | None = None
    ) -> None:
        self._collection = collection
        self._top_k = top_k
        self._client = _get_qdrant_client(qdrant_config)

    async def retrieve(self, query: str) -> list[dict]:
        """Embed query and run nearest-neighbour search in Qdrant."""
        from app.services.knowledge.embedding_service import EmbeddingService
        embedding_svc = EmbeddingService()
        query_vector = await embedding_svc.embed_text(query)

        try:
            results: list[ScoredPoint] = await self._client.search(
                collection_name=self._collection,
                query_vector=query_vector,
                limit=self._top_k,
                with_payload=True,
            )
            return [
                {
                    "content": r.payload.get("content", ""),
                    "source": r.payload.get("source", ""),
                    "source_type": r.payload.get("source_type", "document"),
                    "page": r.payload.get("page"),
                    "score": r.score,
                }
                for r in results
            ]
        except Exception as exc:
            logger.warning(
                "VectorRetriever: search failed",
                collection=self._collection,
                error=str(exc),
            )
            return []

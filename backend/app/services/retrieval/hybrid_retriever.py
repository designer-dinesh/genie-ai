"""
Hybrid retriever: combines Qdrant dense search with BM25 sparse search,
merges and re-ranks results by reciprocal rank fusion (RRF).
"""
from __future__ import annotations

import asyncio

from rank_bm25 import BM25Okapi

from app.core.logging import get_logger
from app.services.retrieval.vector_retriever import VectorRetriever

logger = get_logger(__name__)

# In-memory BM25 corpus per collection (populated during ingestion)
_bm25_corpus: dict[str, list[dict]] = {}


def register_documents(collection: str, documents: list[dict]) -> None:
    """Called by the ingestion service to populate the BM25 index."""
    _bm25_corpus[collection] = documents


class HybridRetriever:
    def __init__(
        self, collection: str, top_k: int = 5, qdrant_config: dict | None = None
    ) -> None:
        self._collection = collection
        self._top_k = top_k
        self._vector = VectorRetriever(
            collection=collection, top_k=top_k, qdrant_config=qdrant_config
        )

    def _bm25_search(self, query: str) -> list[dict]:
        corpus_docs = _bm25_corpus.get(self._collection, [])
        if not corpus_docs:
            return []
        tokenized_corpus = [doc["content"].lower().split() for doc in corpus_docs]
        bm25 = BM25Okapi(tokenized_corpus)
        scores = bm25.get_scores(query.lower().split())
        indexed = sorted(
            enumerate(scores), key=lambda x: x[1], reverse=True
        )
        return [
            {**corpus_docs[i], "score": float(score)}
            for i, score in indexed[:self._top_k]
        ]

    @staticmethod
    def _rrf_merge(dense: list[dict], sparse: list[dict], k: int = 60) -> list[dict]:
        """Reciprocal Rank Fusion."""
        scores: dict[str, float] = {}
        merged: dict[str, dict] = {}

        for rank, doc in enumerate(dense):
            key = doc.get("content", "")[:100]
            scores[key] = scores.get(key, 0.0) + 1 / (k + rank + 1)
            merged[key] = doc

        for rank, doc in enumerate(sparse):
            key = doc.get("content", "")[:100]
            scores[key] = scores.get(key, 0.0) + 1 / (k + rank + 1)
            merged[key] = doc

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        result = []
        for key, score in ranked:
            doc = merged[key].copy()
            doc["score"] = round(score, 4)
            result.append(doc)
        return result

    async def retrieve(self, query: str) -> list[dict]:
        dense_task = self._vector.retrieve(query)
        # BM25 is synchronous; run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        sparse_task = loop.run_in_executor(None, self._bm25_search, query)

        dense_docs, sparse_docs = await asyncio.gather(dense_task, sparse_task)
        merged = self._rrf_merge(dense_docs, sparse_docs)
        return merged[:self._top_k]

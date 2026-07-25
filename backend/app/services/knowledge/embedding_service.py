"""
Embedding service using sentence-transformers.
Provides async-compatible text and batch embedding.
"""
from __future__ import annotations

import asyncio
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@lru_cache(maxsize=4)
def _load_model(model_name: str) -> SentenceTransformer:
    logger.info("Loading embedding model", model=model_name)
    return SentenceTransformer(model_name)


class EmbeddingService:
    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.embedding_model
        self._model = _load_model(self._model_name)

    async def embed_text(self, text: str) -> list[float]:
        loop = asyncio.get_event_loop()
        vector = await loop.run_in_executor(None, self._model.encode, text)
        return vector.tolist()

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        loop = asyncio.get_event_loop()
        vectors = await loop.run_in_executor(None, self._model.encode, texts)
        return [v.tolist() for v in vectors]

"""
Tavily Search Service — web-search fallback for low-confidence responses.
"""
from __future__ import annotations

from app.core.config import get_settings
from app.core.exceptions import WebSearchError
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class TavilySearchService:
    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or settings.tavily_api_key
        self._enabled = settings.tavily_enabled and bool(self._api_key)

    async def search(
        self,
        query: str,
        max_results: int | None = None,
        search_depth: str = "advanced",
    ) -> list[dict]:
        if not self._enabled:
            logger.info("TavilySearch: disabled or no API key configured")
            return []

        from tavily import AsyncTavilyClient
        client = AsyncTavilyClient(api_key=self._api_key)

        try:
            response = await client.search(
                query=query,
                search_depth=search_depth,
                max_results=max_results or settings.tavily_max_results,
                include_raw_content=True,
                include_answer=True,
            )
            results = response.get("results", [])
            logger.info("TavilySearch: results", count=len(results))
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "raw_content": r.get("raw_content", ""),
                    "score": r.get("score", 0.7),
                }
                for r in results
            ]
        except Exception as exc:
            logger.error("TavilySearch: search failed", error=str(exc))
            raise WebSearchError(f"Tavily search failed: {exc}") from exc

"""
Orchestrator Agent — the central brain of the AI platform.

Workflow:
1. Load all enabled slots from DB
2. Dispatch query to all slots in parallel
3. Check aggregate confidence
4. If confidence < threshold → trigger Tavily web search
5. Merge all results into a unified final response
6. Return the complete QueryResponse
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.customer_settings import CustomerSettings
from app.repositories.customer_settings_repository import CustomerSettingsRepository
from app.repositories.slot_repository import SlotRepository
from app.schemas.query import EvidenceItem, QueryRequest, QueryResponse, SlotResult
from app.services.ai_models.factory import create_model_from_slot
from app.services.orchestrator.merger import ResponseMerger
from app.services.orchestrator.parallel_runner import run_parallel_slots
from app.services.web_search.tavily_search import TavilySearchService

logger = get_logger(__name__)
settings = get_settings()


class OrchestratorAgent:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._slot_repo = SlotRepository(db)

    async def execute(
        self,
        request: QueryRequest,
        user_id: str | None = None,
    ) -> QueryResponse:
        start_time = time.monotonic()
        query_id = str(uuid.uuid4())
        logger.info("Orchestrator: starting", query_id=query_id, query=request.query[:80])

        customer_settings: CustomerSettings | None = None
        if user_id:
            customer_settings = await CustomerSettingsRepository(
                self._db
            ).get_or_create_for_user(user_id)

        # ── Step 1: Load slots ─────────────────────────────────────────
        all_slots = await self._slot_repo.list_enabled()
        if request.slot_ids:
            slots = [s for s in all_slots if s.slot_number in request.slot_ids]
        else:
            slots = all_slots

        if not slots:
            return self._empty_response(query_id, request.query, "No enabled slots configured.")

        # ── Step 2: Parallel execution ────────────────────────────────
        logger.info("Orchestrator: dispatching", slot_count=len(slots))
        slot_results: list[SlotResult] = await run_parallel_slots(
            slots,
            request.query,
            user_id=user_id,
            customer_settings=customer_settings,
        )

        successful = [r for r in slot_results if not r.error and r.answer]
        avg_confidence = (
            sum(r.confidence for r in successful) / len(successful)
            if successful else 0.0
        )
        logger.info("Orchestrator: avg confidence", score=avg_confidence)

        # ── Step 3: Web search fallback ───────────────────────────────
        web_evidence: list[EvidenceItem] = []
        web_triggered = False
        if avg_confidence < settings.web_search_fallback_threshold:
            logger.info("Orchestrator: triggering web search fallback")
            try:
                tavily_key = customer_settings.tavily_api_key if customer_settings else ""
                web_results = await TavilySearchService(tavily_key).search(request.query)
                web_evidence = [
                    EvidenceItem(
                        content=r["content"],
                        source=r["url"],
                        source_type="web",
                        relevance_score=r.get("score", 0.7),
                        url=r["url"],
                    )
                    for r in web_results
                ]
                web_triggered = True
            except Exception as exc:
                logger.warning("Orchestrator: web search failed", error=str(exc))

        # ── Step 4: Merge & synthesize ────────────────────────────────
        # Use the highest-confidence slot's model for synthesis
        best_result_slot = max(successful, key=lambda r: r.confidence).slot_number if successful else slots[0].slot_number
        synthesis_slot = next((s for s in slots if s.slot_number == best_result_slot), slots[0])
        synthesis_model = create_model_from_slot(synthesis_slot, customer_settings)
        merger = ResponseMerger(synthesis_model)

        if successful:
            merged = await merger.synthesize(
                query=request.query,
                results=successful,
                web_evidence=web_evidence or None,
            )
        else:
            merged = {
                "final_answer": (
                    "Insufficient evidence to provide a reliable answer. "
                    "Please check your knowledge base or enable web search."
                ),
                "reasoning_summary": "All pipelines failed or returned empty answers.",
                "risk_analysis": "High risk — no verified evidence available.",
                "alternative_suggestions": [],
                "evidence": web_evidence,
            }

        total_tokens = sum(r.tokens_used for r in slot_results)
        processing_ms = int((time.monotonic() - start_time) * 1000)

        all_evidence: list[EvidenceItem] = merged.get("evidence", [])
        doc_refs = list({
            e.source for e in all_evidence if e.source_type != "web"
        })
        web_refs = list({
            e.url or e.source
            for e in all_evidence
            if e.source_type == "web" and e.url
        })

        return QueryResponse(
            query_id=query_id,
            query=request.query,
            final_answer=merged["final_answer"],
            confidence_score=round(avg_confidence, 3),
            reasoning_summary=merged.get("reasoning_summary", ""),
            risk_analysis=merged.get("risk_analysis", ""),
            alternative_suggestions=merged.get("alternative_suggestions", []),
            evidence=all_evidence[:20],
            document_references=doc_refs[:10],
            web_references=web_refs[:10],
            models_used=[f"{s.model_provider}/{s.model_name}" for s in slots],
            rag_architectures_used=list({s.rag_type for s in slots}),
            slot_results=slot_results,
            web_search_triggered=web_triggered,
            total_tokens=total_tokens,
            processing_time_ms=processing_ms,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def _empty_response(query_id: str, query: str, message: str) -> QueryResponse:
        return QueryResponse(
            query_id=query_id,
            query=query,
            final_answer=message,
            confidence_score=0.0,
            reasoning_summary="",
            risk_analysis="",
            alternative_suggestions=[],
            evidence=[],
            document_references=[],
            web_references=[],
            models_used=[],
            rag_architectures_used=[],
            slot_results=[],
            web_search_triggered=False,
            total_tokens=0,
            processing_time_ms=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

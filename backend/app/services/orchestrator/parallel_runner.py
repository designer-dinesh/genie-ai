"""
Parallel pipeline runner — dispatches a query to all enabled slots concurrently
and collects individual SlotResults with timeout handling.
"""
from __future__ import annotations

import asyncio
import time

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.customer_settings import CustomerSettings
from app.models.slot import Slot
from app.schemas.query import SlotResult
from app.services.ai_models.factory import create_model_from_slot
from app.services.rag.factory import create_rag_from_slot

logger = get_logger(__name__)
settings = get_settings()


async def run_single_slot(
    slot: Slot,
    query: str,
    user_id: str | None = None,
    customer_settings: CustomerSettings | None = None,
) -> SlotResult:
    """Run one slot pipeline and return its result."""
    start = time.monotonic()
    model = create_model_from_slot(slot, customer_settings)
    pipeline = create_rag_from_slot(slot, model, user_id, customer_settings)
    try:
        rag_result = await pipeline.run(query)
        latency_ms = int((time.monotonic() - start) * 1000)
        return SlotResult(
            slot_number=slot.slot_number,
            model_provider=slot.model_provider,
            model_name=slot.model_name,
            rag_type=slot.rag_type,
            answer=rag_result.answer,
            confidence=rag_result.confidence,
            reasoning=rag_result.reasoning,
            evidence=rag_result.evidence,
            tokens_used=rag_result.tokens_used,
            latency_ms=latency_ms,
            error=None,
        )
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        logger.error(
            "Slot pipeline failed",
            slot=slot.slot_number,
            error=str(exc),
        )
        return SlotResult(
            slot_number=slot.slot_number,
            model_provider=slot.model_provider,
            model_name=slot.model_name,
            rag_type=slot.rag_type,
            answer="",
            confidence=0.0,
            reasoning="",
            evidence=[],
            tokens_used=0,
            latency_ms=latency_ms,
            error=str(exc),
        )


async def run_parallel_slots(
    slots: list[Slot],
    query: str,
    timeout: float | None = None,
    user_id: str | None = None,
    customer_settings: CustomerSettings | None = None,
) -> list[SlotResult]:
    """
    Execute all slot pipelines in parallel.
    Returns results in slot_number order regardless of completion order.
    """
    effective_timeout = timeout or float(settings.orchestrator_timeout_seconds)

    tasks = [
        asyncio.create_task(run_single_slot(slot, query, user_id, customer_settings))
        for slot in slots
    ]

    done, pending = await asyncio.wait(tasks, timeout=effective_timeout)

    # Cancel any pending tasks
    for task in pending:
        task.cancel()

    # Collect results from completed tasks
    results: list[SlotResult] = []
    for task in done:
        try:
            results.append(task.result())
        except Exception:
            pass  # Error already handled in run_single_slot

    return sorted(results, key=lambda r: r.slot_number)

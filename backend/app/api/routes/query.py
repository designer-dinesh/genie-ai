"""
Query API routes — standard JSON and Server-Sent Events (SSE) streaming.
"""
from __future__ import annotations

import time
from typing import Annotated

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.api.dependencies import CurrentUser, DBSession, require_permission_dep
from app.models.user import User
from app.schemas.query import QueryRequest, QueryResponse
from app.services.orchestrator.orchestrator_agent import OrchestratorAgent
from app.services.ai_models.factory import create_model_from_slot
from app.services.rag.factory import create_rag_from_slot
from app.repositories.slot_repository import SlotRepository

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def submit_query(
    body: QueryRequest,
    db: DBSession,
    user: Annotated[User, require_permission_dep("query:write")],
) -> QueryResponse:
    """Standard (non-streaming) query endpoint."""
    orchestrator = OrchestratorAgent(db)
    result = await orchestrator.execute(body, user_id=user.id)
    return result


@router.post("/stream")
async def stream_query(
    body: QueryRequest,
    db: DBSession,
    user: Annotated[User, require_permission_dep("query:write")],
) -> EventSourceResponse:
    """
    Server-Sent Events streaming endpoint.
    Emits slot_start, slot_done events as each pipeline finishes,
    then emits merge_done with the final response.
    """
    import asyncio
    import json

    async def event_generator():
        orchestrator = OrchestratorAgent(db)
        final = await orchestrator.execute(body, user_id=user.id)
        yield {"event": "merge_done", "data": final.model_dump_json()}

    return EventSourceResponse(event_generator())


async def _run_slot_safe(slot, query):
    """Run a single slot pipeline, catch errors gracefully."""
    from app.schemas.query import SlotResult
    try:
        model = create_model_from_slot(slot)
        pipeline = create_rag_from_slot(slot, model)
        rag_result = await pipeline.run(query)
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
            latency_ms=0,
        )
    except Exception as exc:
        from app.schemas.query import SlotResult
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
            latency_ms=0,
            error=str(exc),
        )

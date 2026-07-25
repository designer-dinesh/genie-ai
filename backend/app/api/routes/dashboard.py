"""
Dashboard metrics API.
"""
from __future__ import annotations

import platform
import time
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentUser, DBSession, require_permission_dep
from app.models.user import User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/metrics")
async def get_metrics(
    db: DBSession,
    _: Annotated[User, require_permission_dep("dashboard:read")],
) -> dict:
    """Return platform health, slot status, and basic system metrics."""
    import psutil  # type: ignore[import]

    cpu_percent = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()

    from app.repositories.slot_repository import SlotRepository
    slot_repo = SlotRepository(db)
    slots = await slot_repo.list_all()

    from app.core.config import get_settings
    settings = get_settings()

    return {
        "system": {
            "cpu_percent": cpu_percent,
            "memory_percent": mem.percent,
            "memory_used_gb": round(mem.used / 1e9, 2),
            "memory_total_gb": round(mem.total / 1e9, 2),
            "platform": platform.system(),
            "python_version": platform.python_version(),
        },
        "slots": [
            {
                "slot_number": s.slot_number,
                "name": s.name,
                "is_enabled": s.is_enabled,
                "model_provider": s.model_provider,
                "model_name": s.model_name,
                "rag_type": s.rag_type,
            }
            for s in slots
        ],
        "config": {
            "confidence_threshold": settings.confidence_threshold,
            "web_search_enabled": settings.tavily_enabled and bool(settings.tavily_api_key),
            "max_parallel_slots": settings.max_parallel_slots,
            "embedding_model": settings.embedding_model,
        },
        "timestamp": time.time(),
    }


@router.get("/health")
async def health_check() -> dict:
    return {"status": "healthy", "timestamp": time.time()}

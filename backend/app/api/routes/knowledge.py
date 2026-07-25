"""
Knowledge ingestion API — upload documents into a slot's vector collection.
"""
from __future__ import annotations
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.api.dependencies import CurrentUser, DBSession, require_permission_dep
from app.core.config import get_settings
from app.models.user import User
from app.services.knowledge.ingestion_service import IngestionService
from app.repositories.slot_repository import SlotRepository
from app.repositories.customer_settings_repository import CustomerSettingsRepository

router = APIRouter(prefix="/knowledge", tags=["Knowledge"])
settings = get_settings()


class IngestionResponse(BaseModel):
    filename: str
    collection: str
    chunks_stored: int
    message: str


@router.post("/upload", response_model=IngestionResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    db: DBSession,
    user: Annotated[User, require_permission_dep("knowledge:write")],
    file: UploadFile = File(...),
    slot_id: str = Form(...),
    chunk_size: int = Form(default=1000),
    chunk_overlap: int = Form(default=200),
) -> IngestionResponse:
    """Upload and index a document into the specified slot's vector collection."""
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"File type '.{ext}' not supported",
        )

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_mb} MB limit",
        )

    slot_repo = SlotRepository(db)
    slot = await slot_repo.get_by_id(slot_id)
    safe_user = user.id.replace("-", "_")
    collection = slot.vector_collection or f"user_{safe_user}_slot_{slot.slot_number}"
    customer_settings = await CustomerSettingsRepository(db).get_or_create_for_user(user.id)
    qdrant_config = {
        "qdrant_host": customer_settings.qdrant_host,
        "qdrant_port": customer_settings.qdrant_port,
        "qdrant_api_key": customer_settings.qdrant_api_key,
    }

    svc = IngestionService(qdrant_config=qdrant_config)
    chunks = await svc.ingest_file(
        file_bytes=content,
        filename=file.filename or "upload",
        collection=collection,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        metadata={"slot_id": slot_id, "user_id": user.id},
    )

    return IngestionResponse(
        filename=file.filename or "upload",
        collection=collection,
        chunks_stored=chunks,
        message=f"Successfully indexed {chunks} chunks into collection '{collection}'",
    )


@router.get("/collections")
async def list_collections(
    user: Annotated[User, require_permission_dep("knowledge:read")],
    db: DBSession,
) -> dict:
    """List all available Qdrant collections."""
    from qdrant_client import AsyncQdrantClient
    customer_settings = await CustomerSettingsRepository(db).get_or_create_for_user(user.id)
    kwargs: dict = {
        "host": customer_settings.qdrant_host or settings.qdrant_host,
        "port": int(customer_settings.qdrant_port or settings.qdrant_port),
    }
    api_key = customer_settings.qdrant_api_key or settings.qdrant_api_key
    if api_key:
        kwargs["api_key"] = api_key
    client = AsyncQdrantClient(**kwargs)
    result = await client.get_collections()
    safe_user = user.id.replace("-", "_")
    return {
        "collections": [
            c.name for c in result.collections
            if c.name.startswith(f"user_{safe_user}_") or not c.name.startswith("user_")
        ]
    }

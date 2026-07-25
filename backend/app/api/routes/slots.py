"""
Slots CRUD API routes.
"""
from __future__ import annotations
from typing import Annotated

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DBSession, require_permission_dep
from app.models.user import User
from app.repositories.slot_repository import SlotRepository
from app.schemas.slot import SlotCreate, SlotOut, SlotUpdate
from app.services.ai_models.factory import SUPPORTED_PROVIDERS
from app.services.rag.factory import SUPPORTED_RAG_TYPES

router = APIRouter(prefix="/slots", tags=["Slots"])


@router.get("", response_model=list[SlotOut])
async def list_slots(
    db: DBSession,
    _: Annotated[User, require_permission_dep("slots:read")],
) -> list[SlotOut]:
    repo = SlotRepository(db)
    slots = await repo.list_all()
    return [SlotOut.model_validate(s) for s in slots]


@router.post("", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
async def create_slot(
    body: SlotCreate,
    db: DBSession,
    _: Annotated[User, require_permission_dep("slots:write")],
) -> SlotOut:
    repo = SlotRepository(db)
    slot = await repo.create(body)
    return SlotOut.model_validate(slot)


@router.get("/{slot_id}", response_model=SlotOut)
async def get_slot(
    slot_id: str,
    db: DBSession,
    _: Annotated[User, require_permission_dep("slots:read")],
) -> SlotOut:
    repo = SlotRepository(db)
    slot = await repo.get_by_id(slot_id)
    return SlotOut.model_validate(slot)


@router.patch("/{slot_id}", response_model=SlotOut)
async def update_slot(
    slot_id: str,
    body: SlotUpdate,
    db: DBSession,
    _: Annotated[User, require_permission_dep("slots:write")],
) -> SlotOut:
    repo = SlotRepository(db)
    slot = await repo.update(slot_id, body)
    return SlotOut.model_validate(slot)


@router.delete("/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_slot(
    slot_id: str,
    db: DBSession,
    _: Annotated[User, require_permission_dep("slots:delete")],
) -> None:
    repo = SlotRepository(db)
    await repo.delete(slot_id)


@router.get("/meta/providers")
async def get_supported_providers(_: CurrentUser) -> dict:
    return {"providers": SUPPORTED_PROVIDERS}


@router.get("/meta/rag-types")
async def get_supported_rag_types(_: CurrentUser) -> dict:
    return {"rag_types": SUPPORTED_RAG_TYPES}

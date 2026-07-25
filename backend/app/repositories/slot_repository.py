"""
Repository for Slot CRUD operations.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ConflictError
from app.models.slot import Slot
from app.schemas.slot import SlotCreate, SlotUpdate


class SlotRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, slot_id: str) -> Slot:
        result = await self._session.get(Slot, slot_id)
        if not result:
            raise NotFoundError(f"Slot '{slot_id}' not found")
        return result

    async def get_by_number(self, number: int) -> Slot | None:
        stmt = select(Slot).where(Slot.slot_number == number)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Slot]:
        stmt = select(Slot).order_by(Slot.slot_number)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_enabled(self) -> list[Slot]:
        stmt = select(Slot).where(Slot.is_enabled == True).order_by(Slot.slot_number)  # noqa: E712
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, data: SlotCreate) -> Slot:
        existing = await self.get_by_number(data.slot_number)
        if existing:
            raise ConflictError(f"Slot #{data.slot_number} already exists")
        slot = Slot(**data.model_dump())
        self._session.add(slot)
        await self._session.flush()
        return slot

    async def update(self, slot_id: str, data: SlotUpdate) -> Slot:
        slot = await self.get_by_id(slot_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(slot, field, value)
        await self._session.flush()
        return slot

    async def delete(self, slot_id: str) -> None:
        slot = await self.get_by_id(slot_id)
        await self._session.delete(slot)
        await self._session.flush()

    async def upsert_defaults(self) -> None:
        """Ensure 4 default slots exist on first run."""
        for n in range(1, 5):
            if not await self.get_by_number(n):
                slot = Slot(
                    slot_number=n,
                    name=f"Slot {n}",
                    description=f"AI Processing Slot {n}",
                    model_provider="ollama",
                    model_name="qwen3:8b",
                    rag_type="hybrid",
                )
                self._session.add(slot)
        await self._session.flush()

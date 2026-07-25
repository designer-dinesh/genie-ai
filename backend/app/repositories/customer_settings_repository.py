"""Repository for per-customer settings."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer_settings import CustomerSettings
from app.schemas.customer_settings import CustomerSettingsIn


class CustomerSettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_for_user(self, user_id: str) -> CustomerSettings | None:
        stmt = select(CustomerSettings).where(CustomerSettings.user_id == user_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_for_user(self, user_id: str) -> CustomerSettings:
        existing = await self.get_for_user(user_id)
        if existing:
            return existing
        settings = CustomerSettings(user_id=user_id)
        self._session.add(settings)
        await self._session.flush()
        return settings

    async def update_for_user(
        self, user_id: str, data: CustomerSettingsIn
    ) -> CustomerSettings:
        settings = await self.get_or_create_for_user(user_id)
        for field, value in data.model_dump().items():
            setattr(settings, field, value)
        await self._session.flush()
        return settings

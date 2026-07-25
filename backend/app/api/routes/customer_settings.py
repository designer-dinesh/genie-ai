"""Authenticated customer settings routes."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DBSession
from app.repositories.customer_settings_repository import CustomerSettingsRepository
from app.schemas.customer_settings import CustomerSettingsIn, CustomerSettingsOut

router = APIRouter(prefix="/customer-settings", tags=["Customer Settings"])


@router.get("", response_model=CustomerSettingsOut)
async def get_customer_settings(
    user: CurrentUser,
    db: DBSession,
) -> CustomerSettingsOut:
    repo = CustomerSettingsRepository(db)
    settings = await repo.get_or_create_for_user(user.id)
    return CustomerSettingsOut.model_validate(settings)


@router.put("", response_model=CustomerSettingsOut)
async def update_customer_settings(
    body: CustomerSettingsIn,
    user: CurrentUser,
    db: DBSession,
) -> CustomerSettingsOut:
    repo = CustomerSettingsRepository(db)
    settings = await repo.update_for_user(user.id, body)
    return CustomerSettingsOut.model_validate(settings)

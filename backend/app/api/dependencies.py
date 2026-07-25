"""
FastAPI dependency injection: DB session, current user, RBAC guards.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import UserRole, get_token_subject, has_permission
from app.db.session import AsyncSession, get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db():
        yield session


DBSession = Annotated[AsyncSession, Depends(get_db_session)]


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Security(bearer_scheme),
    ],
    db: DBSession,
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )
    try:
        user_id = get_token_subject(credentials.credentials)
        repo = UserRepository(db)
        user = await repo.get_by_id(user_id)
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled",
            )
        return user
    except (AuthenticationError, Exception) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_permission_dep(permission: str):
    """Factory that returns an Annotated type for use as a FastAPI dependency."""

    async def _check(user: CurrentUser) -> User:
        if not has_permission(user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required",
            )
        return user

    return Depends(_check)


# Pre-built Annotated permission deps for common scopes
def permission(perm: str) -> User:
    """Inline permission check — use as: user: Annotated[User, Depends(permission('x:read'))]"""
    return require_permission_dep(perm)

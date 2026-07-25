"""
Security utilities: JWT creation/validation, password hashing, RBAC.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from enum import StrEnum
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError

settings = get_settings()

# ── Password Hashing ──────────────────────────────────────────────────────────

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT ───────────────────────────────────────────────────────────────────────

ALGORITHM = "HS256"


def create_access_token(subject: str | int, extra: dict[str, Any] | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload: dict[str, Any] = {"sub": str(subject), "exp": expire, "type": "access"}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def create_refresh_token(subject: str | int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    payload: dict[str, Any] = {"sub": str(subject), "exp": expire, "type": "refresh"}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        return payload
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc


def get_token_subject(token: str) -> str:
    payload = decode_token(token)
    sub: str | None = payload.get("sub")
    if sub is None:
        raise AuthenticationError("Token has no subject")
    return sub


# ── Role-Based Access Control ─────────────────────────────────────────────────


class UserRole(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


# Ordered by privilege level (higher index = higher privilege)
ROLE_HIERARCHY: list[UserRole] = [
    UserRole.VIEWER,
    UserRole.ANALYST,
    UserRole.ADMIN,
    UserRole.SUPER_ADMIN,
]

# Permissions per role
ROLE_PERMISSIONS: dict[UserRole, set[str]] = {
    UserRole.VIEWER: {"query:read", "history:read"},
    UserRole.ANALYST: {
        "query:read",
        "query:write",
        "history:read",
        "knowledge:read",
    },
    UserRole.ADMIN: {
        "query:read",
        "query:write",
        "history:read",
        "history:delete",
        "knowledge:read",
        "knowledge:write",
        "knowledge:delete",
        "slots:read",
        "slots:write",
        "dashboard:read",
        "users:read",
        "settings:read",
        "settings:write",
    },
    UserRole.SUPER_ADMIN: {
        "query:read",
        "query:write",
        "history:read",
        "history:delete",
        "knowledge:read",
        "knowledge:write",
        "knowledge:delete",
        "slots:read",
        "slots:write",
        "slots:delete",
        "dashboard:read",
        "dashboard:write",
        "users:read",
        "users:write",
        "users:delete",
        "settings:read",
        "settings:write",
        "audit:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    try:
        user_role = UserRole(role)
    except ValueError:
        return False
    return permission in ROLE_PERMISSIONS.get(user_role, set())


def require_permission(role: str, permission: str) -> None:
    if not has_permission(role, permission):
        raise PermissionDeniedError(
            f"Role '{role}' does not have permission '{permission}'"
        )


def role_gte(role: str, minimum: UserRole) -> bool:
    """Return True if `role` is greater than or equal to `minimum` in hierarchy."""
    try:
        idx_role = ROLE_HIERARCHY.index(UserRole(role))
        idx_min = ROLE_HIERARCHY.index(minimum)
        return idx_role >= idx_min
    except ValueError:
        return False

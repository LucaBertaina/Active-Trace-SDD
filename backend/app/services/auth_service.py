"""Auth service — login, logout, JWT refresh rotation.

This module implements the core authentication flows:

- ``authenticate_user`` — credential validation (email + password).
- ``login`` — emits JWT pair or temp_token (for 2FA gate).
- ``logout`` — marks a refresh token as consumed.
- ``refresh`` — rotates refresh tokens with reuse detection.

All functions are stateless — the DB session is injected as the first
argument.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Union

from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository


# ── Domain exceptions ────────────────────────────────────────────────────


class InactiveUserError(Exception):
    """Raised when an inactive user attempts to authenticate."""


class RefreshReuseError(Exception):
    """Raised when a refresh token that was already used is presented again.

    The caller should revoke all sessions for the affected user.
    """


# ── Result types ─────────────────────────────────────────────────────────


@dataclass
class TokenPair:
    """Successful login result — issued when 2FA is disabled."""

    access_token: str
    refresh_token: str


@dataclass
class TempTokenResult:
    """Login result when 2FA is enabled — a temp_token is issued."""

    temp_token: str


LoginResult = Union[TokenPair, TempTokenResult]


# ── Public API ───────────────────────────────────────────────────────────


async def _find_user_across_tenants(
    db: AsyncSession,
    email: str,
) -> User | None:
    """Search for a user by email across all active tenants.

    Used when the client does **not** provide an ``X-Tenant-ID`` header.
    Iterates active tenants and returns the first matching user.

    Args:
        db: Async database session.
        email: User's email address.

    Returns:
        The first matching ``User``, or ``None`` if not found in any tenant.
    """
    from app.repositories.tenant import TenantRepository

    tenant_repo = TenantRepository(db)
    tenants = await tenant_repo.get_active()

    for tenant in tenants:
        user_repo = UserRepository(db, tenant_id=tenant.id)
        user = await user_repo.find_by_email(tenant.id, email)
        if user is not None:
            return user

    return None


async def authenticate_user(
    db: AsyncSession,
    tenant_id: uuid.UUID | None,
    email: str,
    password: str,
) -> User | None:
    """Validate credentials and return the matching ``User``.

    Args:
        db: Async database session.
        tenant_id: Tenant to scope the lookup to, or ``None`` to search
            across all active tenants.
        email: User's email address.
        password: User's plaintext password.

    Returns:
        The authenticated ``User``, or ``None`` if credentials are invalid.

    Raises:
        InactiveUserError: If the user's ``is_active`` is ``False``.
    """
    if tenant_id is not None:
        user_repo = UserRepository(db, tenant_id=tenant_id)
        user = await user_repo.find_by_email(tenant_id, email)
    else:
        user = await _find_user_across_tenants(db, email)

    if user is None:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        raise InactiveUserError("Account is disabled")

    return user


async def login(
    db: AsyncSession,
    tenant_id: uuid.UUID | None,
    email: str,
    password: str,
) -> LoginResult | None:
    """Authenticate a user and issue a token pair or a temp token for 2FA.

    Args:
        db: Async database session.
        tenant_id: Tenant to scope the lookup to.
        email: User's email address.
        password: User's plaintext password.

    Returns:
        ``TokenPair`` if 2FA is disabled, ``TempTokenResult`` if 2FA is
        enabled, or ``None`` if credentials are invalid.
    """
    try:
        user = await authenticate_user(db, tenant_id, email, password)
    except InactiveUserError:
        raise

    if user is None:
        return None

    if user.totp_enabled:
        # Issue a short-lived temp token for the 2FA gate
        settings = get_settings()
        from jose import jwt as jose_jwt

        temp_payload = {
            "sub": str(user.id),
            "jti": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=settings.TEMP_TOKEN_EXPIRE_MINUTES),
            "type": "temp",
        }
        temp_token = jose_jwt.encode(temp_payload, settings.SECRET_KEY, algorithm="HS256")
        return TempTokenResult(temp_token=temp_token)

    # No 2FA — issue JWT pair
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "tenant_id": str(user.tenant_id),
            "roles": user.roles,
        },
    )

    refresh_token_str = create_refresh_token(str(user.id))
    rt_payload = verify_token(refresh_token_str, expected_type="refresh")

    # Persist the refresh token
    rt_repo = RefreshTokenRepository(db)
    expires_at = datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc)
    await rt_repo.create(
        jti=rt_payload["jti"],
        user_id=user.id,
        expires_at=expires_at,
    )

    return TokenPair(access_token=access_token, refresh_token=refresh_token_str)


async def logout(db: AsyncSession, refresh_token_str: str) -> None:
    """Mark a refresh token as used (consumed).

    Idempotent — does nothing if the token is already used, expired, or
    invalid.

    Args:
        db: Async database session.
        refresh_token_str: The JWT refresh token string.
    """
    rt_repo = RefreshTokenRepository(db)
    try:
        payload = verify_token(refresh_token_str, expected_type="refresh")
        jti = payload.get("jti")
        if jti:
            await rt_repo.mark_used(jti)
    except JWTError:
        # Expired, tampered, or invalid — idempotent
        pass


async def refresh(db: AsyncSession, refresh_token_str: str) -> TokenPair:
    """Rotate a refresh token: mark old as used and issue a new pair.

    Implements **reuse detection**: if the presented token has already been
    used, ALL refresh tokens for that user are revoked (force re-login).

    Args:
        db: Async database session.
        refresh_token_str: The JWT refresh token string.

    Returns:
        A new ``TokenPair`` with fresh access + refresh tokens.

    Raises:
        JWTError: If the token is expired, tampered, or wrong type.
        RefreshReuseError: If the token was already consumed.
    """
    payload = verify_token(refresh_token_str, expected_type="refresh")
    jti = payload["jti"]
    user_id = uuid.UUID(payload["sub"])

    rt_repo = RefreshTokenRepository(db)
    stored = await rt_repo.find_by_jti(jti)

    if stored is None:
        # Token not in DB — could be a forged JTI — treat as invalid
        raise JWTError("Refresh token not found")

    if stored.used_at is not None:
        # Reuse detected! Revoke ALL tokens for this user
        await rt_repo.revoke_all_for_user(user_id)
        raise RefreshReuseError("Refresh token reuse detected — all sessions revoked")

    # Mark the old token as used
    await rt_repo.mark_used(jti)

    # Fetch user to get roles for the new access token
    from app.repositories.user_repository import UserRepository

    user_repo = UserRepository(db)
    user = await user_repo.find_by_id(user_id)
    if user is None:
        raise JWTError("User not found")

    # Issue new pair
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "tenant_id": str(user.tenant_id),
            "roles": user.roles,
        },
    )

    new_refresh_str = create_refresh_token(str(user.id))
    new_payload = verify_token(new_refresh_str, expected_type="refresh")
    expires_at = datetime.fromtimestamp(new_payload["exp"], tz=timezone.utc)
    await rt_repo.create(
        jti=new_payload["jti"],
        user_id=user.id,
        expires_at=expires_at,
    )

    return TokenPair(access_token=access_token, refresh_token=new_refresh_str)


__all__ = [
    "InactiveUserError",
    "RefreshReuseError",
    "TokenPair",
    "TempTokenResult",
    "LoginResult",
    "authenticate_user",
    "login",
    "logout",
    "refresh",
]

"""Password recovery service — forgot and reset flows.

This module implements the password recovery flow:

1. ``forgot_password`` — generates a single-use recovery token for an email.
2. ``reset_password`` — validates the token and updates the password.

For MVP, recovery URLs are logged instead of sent via email.  Email
integration is a future concern (worker de comunicaciones).
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_email, hash_password
from app.models.user import User
from app.repositories.recovery_token_repository import RecoveryTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


# ── Domain exceptions ────────────────────────────────────────────────────


class RecoveryTokenExpiredError(Exception):
    """Raised when a recovery token has expired."""


class RecoveryTokenUsedError(Exception):
    """Raised when a recovery token has already been consumed."""


class RecoveryTokenInvalidError(Exception):
    """Raised when a recovery token does not exist."""


# ── Public API ───────────────────────────────────────────────────────────


async def forgot_password(db: AsyncSession, email: str) -> None:
    """Generate a single-use recovery token for the given email.

    If the email exists, a ``RecoveryToken`` record is created and the
    recovery URL is logged (MVP).  If the email does NOT exist, the function
    returns silently — no user enumeration.

    Args:
        db: Async database session.
        email: The email address to send a recovery link to.
    """
    settings = get_settings()

    # Look up user by email — search across all tenants for MVP
    # (a tenant-scoped lookup would require tenant context in the request)
    from sqlalchemy import select

    user_query = await db.execute(
        select(User).where(
            User.email_hash == hash_email(email),
            User.deleted_at.is_(None),
        )
    )
    user = user_query.unique().scalar_one_or_none()

    if user is None:
        # Don't reveal whether the email exists
        return

    # Generate a unique recovery token
    token_value = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.RECOVERY_TOKEN_EXPIRE_MINUTES,
    )

    recovery_repo = RecoveryTokenRepository(db)
    await recovery_repo.create(
        user_id=user.id,
        token=token_value,
        expires_at=expires_at,
    )

    # MVP: log the recovery URL instead of sending email
    logger.info(
        "Password recovery for user=%s email=%s: "
        "POST /api/auth/reset with token=%s (expires at %s)",
        user.id, email, token_value, expires_at.isoformat(),
    )


async def reset_password(db: AsyncSession, token: str, new_password: str) -> None:
    """Reset a user's password using a recovery token.

    Args:
        db: Async database session.
        token: The single-use recovery token string.
        new_password: The new plaintext password.

    Raises:
        RecoveryTokenInvalidError: If the token does not exist.
        RecoveryTokenExpiredError: If the token has expired.
        RecoveryTokenUsedError: If the token was already consumed.
    """
    recovery_repo = RecoveryTokenRepository(db)
    rt = await recovery_repo.find_by_token(token)

    if rt is None:
        raise RecoveryTokenInvalidError("Invalid token")

    if rt.used_at is not None:
        raise RecoveryTokenUsedError("Token already used")

    if rt.expires_at < datetime.now(timezone.utc):
        raise RecoveryTokenExpiredError("Token expired")

    # Update password
    user_repo = UserRepository(db)
    user = await user_repo.find_by_id(rt.user_id)
    if user is None:
        raise RecoveryTokenInvalidError("User not found")

    user.password_hash = hash_password(new_password)

    # Mark token as used
    await recovery_repo.mark_used(token)

    # Revoke ALL refresh tokens for this user (force re-login)
    rt_repo = RefreshTokenRepository(db)
    await rt_repo.revoke_all_for_user(rt.user_id)

    await db.flush()


__all__ = [
    "RecoveryTokenExpiredError",
    "RecoveryTokenUsedError",
    "RecoveryTokenInvalidError",
    "forgot_password",
    "reset_password",
]

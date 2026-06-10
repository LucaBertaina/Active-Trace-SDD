"""Two-factor authentication service — TOTP enrollment, verification, and login gate.

This module implements the 2FA flow using TOTP (RFC 6238):

1. ``enroll_2fa`` — generates a TOTP secret, stores it encrypted, returns provisioning URI.
2. ``verify_2fa_enroll`` — validates a TOTP code to confirm enrollment, enables 2FA.
3. ``authenticate_2fa`` — validates a temp_token + TOTP code and emits a JWT pair.

Temp tokens are tracked in-memory for single-use detection (MVP). In production,
this should be replaced with Redis or a database-backed store.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pyotp
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decrypt_value,
    encrypt_value,
    verify_token,
)
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository


# ── Domain exceptions ────────────────────────────────────────────────────


class TwoFactorAlreadyEnabledError(Exception):
    """Raised when attempting to enroll for 2FA when it is already enabled."""


class TempTokenConsumedError(Exception):
    """Raised when a previously consumed temp_token is presented."""


class InvalidTOTPError(Exception):
    """Raised when the provided TOTP code is invalid."""


# ── In-memory consumed temp-token tracker (MVP only) ────────────────────
# Tracks JTIs of consumed temp tokens.  Resets on service restart.
# In production, replace with Redis or DB-backed store.
_consumed_temp_tokens: set[str] = set()


# ── Result types ─────────────────────────────────────────────────────────


@dataclass
class EnrollResult:
    """Result of a 2FA enrollment request."""

    secret: str
    provisioning_uri: str


# ── Public API ───────────────────────────────────────────────────────────


async def enroll_2fa(db: AsyncSession, user: User) -> EnrollResult:
    """Generate a TOTP secret and provisioning URI for the given user.

    The secret is encrypted and stored in the user's ``totp_secret`` field.
    ``totp_enabled`` remains ``False`` until the user verifies a code.

    Args:
        db: Async database session.
        user: The user to enroll (must have ``totp_enabled=False``).

    Returns:
        ``EnrollResult`` with the plaintext secret and provisioning URI.

    Raises:
        TwoFactorAlreadyEnabledError: If the user already has 2FA enabled.
    """
    if user.totp_enabled:
        raise TwoFactorAlreadyEnabledError("2FA already enabled")

    settings = get_settings()
    totp = pyotp.TOTP(pyotp.random_base32())
    secret = totp.secret

    # Store encrypted secret
    user.totp_secret = encrypt_value(secret)
    await db.flush()

    provisioning_uri = totp.provisioning_uri(
        name=user.email,
        issuer_name=settings.TOTP_ISSUER_NAME,
    )

    return EnrollResult(secret=secret, provisioning_uri=provisioning_uri)


async def verify_2fa_enroll(db: AsyncSession, user: User, totp_code: str) -> bool:
    """Confirm 2FA enrollment by validating a TOTP code.

    If the code is valid, ``totp_enabled`` is set to ``True``.

    Args:
        db: Async database session.
        user: The user confirming enrollment.
        totp_code: The 6-digit code from the authenticator app.

    Returns:
        ``True`` if the code is valid and 2FA was enabled,
        ``False`` if the code is invalid.
    """
    if not user.totp_secret:
        return False

    secret = decrypt_value(user.totp_secret)
    totp = pyotp.TOTP(secret)

    if not totp.verify(totp_code):
        return False

    user.totp_enabled = True
    await db.flush()
    return True


async def authenticate_2fa(
    db: AsyncSession,
    temp_token: str,
    totp_code: str,
):
    """Complete 2FA login: validate temp_token + TOTP code and issue JWT pair.

    Args:
        db: Async database session.
        temp_token: Short-lived JWT obtained from login for 2FA users.
        totp_code: 6-digit TOTP code.

    Returns:
        A ``TokenPair`` with fresh access + refresh tokens.

    Raises:
        JWTError: If the temp_token is invalid, expired, or wrong type.
        TempTokenConsumedError: If the temp_token was already used.
        InvalidTOTPError: If the TOTP code is invalid.
    """
    # Import here to avoid circular imports
    from app.services.auth_service import TokenPair
    from app.repositories.user_repository import UserRepository

    # Verify temp token
    payload = verify_token(temp_token, expected_type="temp")
    user_id = uuid.UUID(payload["sub"])

    # Check for reuse
    jti = payload.get("jti")
    if jti and jti in _consumed_temp_tokens:
        raise TempTokenConsumedError("Temp token already consumed")

    # Look up user
    user_repo = UserRepository(db)
    user = await user_repo.find_by_id(user_id)
    if user is None:
        raise JWTError("User not found")

    # Validate TOTP code
    if not user.totp_secret:
        raise InvalidTOTPError("2FA not configured")

    secret = decrypt_value(user.totp_secret)
    totp = pyotp.TOTP(secret)

    if not totp.verify(totp_code):
        raise InvalidTOTPError("Invalid 2FA code")

    # Mark temp token as consumed (single-use)
    if jti:
        _consumed_temp_tokens.add(jti)

    # Issue JWT pair
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "tenant_id": str(user.tenant_id),
            "roles": user.roles,
        },
    )

    refresh_token_str = create_refresh_token(str(user.id))
    rt_payload = verify_token(refresh_token_str, expected_type="refresh")

    rt_repo = RefreshTokenRepository(db)
    expires_at = datetime.fromtimestamp(rt_payload["exp"], tz=timezone.utc)
    await rt_repo.create(
        jti=rt_payload["jti"],
        user_id=user.id,
        expires_at=expires_at,
    )

    return TokenPair(access_token=access_token, refresh_token=refresh_token_str)


__all__ = [
    "TwoFactorAlreadyEnabledError",
    "TempTokenConsumedError",
    "InvalidTOTPError",
    "EnrollResult",
    "enroll_2fa",
    "verify_2fa_enroll",
    "authenticate_2fa",
]

"""Auth router — login, logout, refresh, 2FA, password recovery.

All endpoints are registered under ``/api/v1/auth`` via the router.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.dependencies import get_current_user, get_db
from app.core.rate_limit import limiter
from app.schemas.auth import (
    Authenticate2FARequest,
    CurrentUser,
    Enroll2FAResponse,
    ForgotRequest,
    LoginRequest,
    LoginResponse,
    LoginResponse2FA,
    LogoutRequest,
    RefreshRequest,
    RefreshResponse,
    ResetRequest,
    SessionResponse,
    SessionUser,
    Verify2FARequest,
)
from app.services import auth_service
from app.services import recovery_service
from app.services import two_factor_service
from app.services.auth_service import InactiveUserError, RefreshReuseError, TempTokenResult
from app.services.recovery_service import (
    RecoveryTokenExpiredError,
    RecoveryTokenInvalidError,
    RecoveryTokenUsedError,
)
from app.services.two_factor_service import (
    InvalidTOTPError,
    TempTokenConsumedError,
    TwoFactorAlreadyEnabledError,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/login
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/login")
@limiter.limit("5/minute")
async def login(
    request: Request,
    body: LoginRequest,
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    db: AsyncSession = Depends(get_db),
):
    """Authenticate with email + password.

    Returns a JWT pair (access + refresh) for non-2FA users, or a
    ``temp_token`` for users with 2FA enabled.
    """
    tenant_id = uuid.UUID(x_tenant_id) if x_tenant_id else None

    try:
        result = await auth_service.login(db, tenant_id, body.email, body.password)
    except InactiveUserError:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Account is disabled")
    except JWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    if result is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if isinstance(result, TempTokenResult):
        return JSONResponse(
            content=LoginResponse2FA(temp_token=result.temp_token).model_dump(),
            status_code=status.HTTP_200_OK,
        )

    settings = get_settings()
    return JSONResponse(
        content=LoginResponse(
            access_token=result.access_token,
            refresh_token=result.refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ).model_dump(),
        status_code=status.HTTP_200_OK,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /auth/session
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/session", response_model=SessionResponse)
async def get_session(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the current user's profile and effective permissions.

    Used by the frontend to hydrate session after login or page refresh.
    """
    from app.services.permiso_service import resolve_effective_permissions

    permisos = await resolve_effective_permissions(
        db, current_user.roles, user_id=current_user.id,
    )

    return SessionResponse(
        user=SessionUser(
            id=current_user.id,
            email=current_user.email,
            nombre=current_user.nombre,
            apellido=current_user.apellidos,
            rol=current_user.roles[0] if current_user.roles else "",
        ),
        permissions=sorted(permisos),
    )


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/refresh
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/refresh")
async def refresh(
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """Rotate a refresh token — issue a new access + refresh pair.

    Implements **reuse detection**: if a consumed token is presented,
    all sessions for that user are revoked.
    """
    try:
        result = await auth_service.refresh(db, body.refresh_token)
    except RefreshReuseError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected — all sessions revoked",
        )
    except JWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc))

    return RefreshResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
    )


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/logout
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/logout")
async def logout(
    body: LogoutRequest,
    db: AsyncSession = Depends(get_db),
):
    """Mark a refresh token as consumed (logged out).

    Idempotent: invalid tokens are silently ignored.
    """
    await auth_service.logout(db, body.refresh_token)
    return {"detail": "Logged out"}


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/enroll
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/2fa/enroll",
    response_model=Enroll2FAResponse,
)
async def enroll_2fa(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a TOTP secret and provisioning URI for the authenticated user.

    Requires the user to **not** already have 2FA enabled.
    """
    try:
        from app.models.user import User
        from app.repositories.user_repository import UserRepository

        user_repo = UserRepository(db, tenant_id=current_user.tenant_id)
        user = await user_repo.find_by_id(current_user.id)
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

        result = await two_factor_service.enroll_2fa(db, user)
    except TwoFactorAlreadyEnabledError:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="2FA already enabled",
        )

    return Enroll2FAResponse(secret=result.secret, provisioning_uri=result.provisioning_uri)


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/verify
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/2fa/verify")
async def verify_2fa(
    body: Verify2FARequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Confirm 2FA enrollment by validating a TOTP code.

    If the code is correct, ``totp_enabled`` is set to ``True`` for the
    authenticated user.
    """
    from app.models.user import User
    from app.repositories.user_repository import UserRepository

    user_repo = UserRepository(db, tenant_id=current_user.tenant_id)
    user = await user_repo.find_by_id(current_user.id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

    success = await two_factor_service.verify_2fa_enroll(db, user, body.totp_code)
    if not success:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Invalid TOTP code")

    return {"detail": "2FA enabled"}


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/2fa/authenticate
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/2fa/authenticate")
async def authenticate_2fa(
    body: Authenticate2FARequest,
    db: AsyncSession = Depends(get_db),
):
    """Complete 2FA login by providing a ``temp_token`` and a TOTP code.

    Returns a JWT pair (access + refresh) on success.
    """
    try:
        result = await two_factor_service.authenticate_2fa(db, body.temp_token, body.totp_code)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except JWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except InvalidTOTPError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Invalid 2FA code")
    except TempTokenConsumedError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Temp token already consumed")

    from app.services.auth_service import TokenPair

    if not isinstance(result, TokenPair):
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Unexpected result")

    return LoginResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        expires_in=get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/forgot
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/forgot")
async def forgot(
    body: ForgotRequest,
    db: AsyncSession = Depends(get_db),
):
    """Request a password reset token.

    Always returns 200 (no user enumeration). If the email exists, a
    single-use recovery token is created and logged.
    """
    await recovery_service.forgot_password(db, body.email)
    return {"detail": "If the email exists, a recovery token has been sent"}


# ══════════════════════════════════════════════════════════════════════════════
# POST /auth/reset
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/reset")
async def reset(
    body: ResetRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reset a password using a recovery token.

    The token must be valid, non-expired, and not previously used.
    """
    try:
        await recovery_service.reset_password(db, body.token, body.new_password)
    except RecoveryTokenInvalidError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    except RecoveryTokenExpiredError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Token expired")
    except RecoveryTokenUsedError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Token already used")

    return {"detail": "Password reset successfully"}

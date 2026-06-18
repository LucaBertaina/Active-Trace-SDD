"""Pydantic schemas for authentication — request/response DTOs.

All schemas use ``extra='forbid'`` so that unknown fields in requests or
responses are rejected at the validation boundary.
"""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


# ══════════════════════════════════════════════════════════════════════════════
# Auth — Login / Logout
# ══════════════════════════════════════════════════════════════════════════════


class LoginRequest(BaseModel):
    """POST /api/auth/login request body."""

    model_config = ConfigDict(extra="forbid")

    email: str
    password: str


class LoginResponse(BaseModel):
    """Successful login response for users without 2FA."""

    model_config = ConfigDict(extra="forbid")

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 900  # 15 minutes in seconds


class LoginResponse2FA(BaseModel):
    """Login response when the user has 2FA enabled."""

    model_config = ConfigDict(extra="forbid")

    requires_2fa: bool = True
    temp_token: str


class RefreshRequest(BaseModel):
    """POST /api/auth/refresh request body."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str


class RefreshResponse(BaseModel):
    """Successful refresh response."""

    model_config = ConfigDict(extra="forbid")

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LogoutRequest(BaseModel):
    """POST /api/auth/logout request body."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str


# ══════════════════════════════════════════════════════════════════════════════
# 2FA — Enrollment, Verification, Authentication
# ══════════════════════════════════════════════════════════════════════════════


class Enroll2FAResponse(BaseModel):
    """Response for 2FA enrollment request."""

    model_config = ConfigDict(extra="forbid")

    secret: str
    provisioning_uri: str


class Verify2FARequest(BaseModel):
    """POST /api/auth/2fa/verify request body."""

    model_config = ConfigDict(extra="forbid")

    totp_code: str


class Authenticate2FARequest(BaseModel):
    """POST /api/auth/2fa/authenticate request body."""

    model_config = ConfigDict(extra="forbid")

    temp_token: str
    totp_code: str


# ══════════════════════════════════════════════════════════════════════════════
# Password Recovery
# ══════════════════════════════════════════════════════════════════════════════


class ForgotRequest(BaseModel):
    """POST /api/auth/forgot request body."""

    model_config = ConfigDict(extra="forbid")

    email: str


class ResetRequest(BaseModel):
    """POST /api/auth/reset request body."""

    model_config = ConfigDict(extra="forbid")

    token: str
    new_password: str


# ══════════════════════════════════════════════════════════════════════════════
# Current User (resolved from JWT)
# ══════════════════════════════════════════════════════════════════════════════


class CurrentUser(BaseModel):
    """Authenticated user resolved from a valid JWT access token.

    This is returned by the ``get_current_user`` dependency and is available
    in every authenticated request handler.

    When an impersonation session is active, ``impersonado_id`` contains the
    UUID of the user being impersonated.  ``id`` remains the actor's UUID.
    """

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    tenant_id: uuid.UUID
    roles: list[str]
    email: str
    nombre: str
    apellidos: str
    estado: str = "ACTIVO"
    impersonado_id: uuid.UUID | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Session (user info + permissions for frontend hydration)
# ══════════════════════════════════════════════════════════════════════════════


class SessionUser(BaseModel):
    """User info as exposed to the frontend session endpoint."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    email: str
    nombre: str
    apellido: str
    rol: str
    avatar_url: str | None = None


class SessionResponse(BaseModel):
    """Response for ``GET /auth/session`` — user profile + permissions."""

    model_config = ConfigDict(extra="forbid")

    user: SessionUser
    permissions: list[str]

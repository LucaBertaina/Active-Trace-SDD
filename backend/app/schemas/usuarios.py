"""Pydantic schemas for usuario management — PII, estado, and profile data.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas use ``from_attributes=True`` for ORM serialization.

**Security note**: ``UsuarioResponse`` exposes PII (decrypted). It MUST
only be returned to users with ``usuarios:gestionar`` permission.
``UsuarioListResponse`` deliberately excludes sensitive PII fields.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ══════════════════════════════════════════════════════════════════════════════
# Usuario — Create
# ══════════════════════════════════════════════════════════════════════════════


class UsuarioCreate(BaseModel):
    """Request schema for creating a user with PII and profile data."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    nombre: str = Field(..., max_length=100)
    apellidos: str = Field(..., max_length=100)
    # PII fields (these will be encrypted at rest)
    dni: str | None = Field(default=None, max_length=255)
    cuil: str | None = Field(default=None, max_length=255)
    cbu: str | None = Field(default=None, max_length=255)
    alias_cbu: str | None = Field(default=None, max_length=255)
    # Business fields
    banco: str | None = Field(default=None, max_length=100)
    regional: str | None = Field(default=None, max_length=100)
    legajo: str | None = Field(default=None, max_length=50)
    legajo_profesional: str | None = Field(default=None, max_length=50)
    facturador: bool = False


# ══════════════════════════════════════════════════════════════════════════════
# Usuario — Update
# ══════════════════════════════════════════════════════════════════════════════


class UsuarioUpdate(BaseModel):
    """Request schema for updating a user (partial)."""

    model_config = ConfigDict(extra="forbid")

    email: str | None = Field(default=None, max_length=255)
    nombre: str | None = Field(default=None, max_length=100)
    apellidos: str | None = Field(default=None, max_length=100)
    # PII fields
    dni: str | None = Field(default=None, max_length=255)
    cuil: str | None = Field(default=None, max_length=255)
    cbu: str | None = Field(default=None, max_length=255)
    alias_cbu: str | None = Field(default=None, max_length=255)
    # Business fields
    banco: str | None = Field(default=None, max_length=100)
    regional: str | None = Field(default=None, max_length=100)
    legajo: str | None = Field(default=None, max_length=50)
    legajo_profesional: str | None = Field(default=None, max_length=50)
    facturador: bool | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Usuario — Estado Update
# ══════════════════════════════════════════════════════════════════════════════


class UsuarioEstadoUpdate(BaseModel):
    """Request schema for updating only the user's estado."""

    model_config = ConfigDict(extra="forbid")

    estado: str = Field(..., pattern=r"^(ACTIVO|INACTIVO)$")


# ══════════════════════════════════════════════════════════════════════════════
# Usuario — Response (full, with decrypted PII)
# ══════════════════════════════════════════════════════════════════════════════


class UsuarioResponse(BaseModel):
    """Full user profile with decrypted PII.

    ⚠️ Only expose this to users with ``usuarios:gestionar`` permission.
    """

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    email: str
    nombre: str
    apellidos: str
    # PII (decrypted)
    dni: str | None = None
    cuil: str | None = None
    cbu: str | None = None
    alias_cbu: str | None = None
    # Business fields
    banco: str | None = None
    regional: str | None = None
    legajo: str | None = None
    legajo_profesional: str | None = None
    facturador: bool = False
    # Status
    estado: str
    is_active: bool = True
    # Timestamps
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Usuario — List Response (no PII)
# ══════════════════════════════════════════════════════════════════════════════


class UsuarioListResponse(BaseModel):
    """User summary for listings — excludes sensitive PII fields."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    email: str
    nombre: str
    apellidos: str
    # Business fields (non-PII)
    regional: str | None = None
    legajo: str | None = None
    facturador: bool = False
    # Status
    estado: str
    is_active: bool = True
    created_at: datetime


__all__ = [
    "UsuarioCreate",
    "UsuarioUpdate",
    "UsuarioEstadoUpdate",
    "UsuarioResponse",
    "UsuarioListResponse",
]

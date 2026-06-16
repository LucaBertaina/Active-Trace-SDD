"""Pydantic schemas for perfil (user profile) endpoints.

PerfilResponse exposes all user fields with decrypted PII for the
authenticated user. PerfilUpdate only allows editing non-PII fields
and PII fields that the user is allowed to change (CUIL excluded).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PerfilResponse(BaseModel):
    """Full user profile with decrypted PII for the authenticated user.

    ⚠️ Only return this to the authenticated user themselves.
    """

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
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
    # Timestamps
    created_at: datetime
    updated_at: datetime


class PerfilUpdate(BaseModel):
    """Editable profile fields for the authenticated user.

    CUIL is intentionally excluded — it's read-only and can only be
    changed by users with ``usuarios:gestionar`` permission.
    """

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, max_length=100)
    apellidos: str | None = Field(default=None, max_length=100)
    banco: str | None = Field(default=None, max_length=100)
    cbu: str | None = Field(default=None, max_length=255)
    alias_cbu: str | None = Field(default=None, max_length=255)
    regional: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=255)
    legajo: str | None = Field(default=None, max_length=50)
    legajo_profesional: str | None = Field(default=None, max_length=50)
    facturador: bool | None = None


__all__ = [
    "PerfilResponse",
    "PerfilUpdate",
]

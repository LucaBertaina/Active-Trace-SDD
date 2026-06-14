"""Pydantic schemas for the Aviso (notice) domain.

All schemas enforce ``extra='forbid'`` (reject unknown fields) and
response schemas support ``from_attributes=True`` for ORM mapping.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AlcanceAviso, SeveridadAviso


# ── Create ───────────────────────────────────────────────────────────────────


class AvisoCreateSchema(BaseModel):
    """Request schema for creating a new aviso (notice)."""

    alcance: AlcanceAviso
    severidad: SeveridadAviso
    titulo: str = Field(..., min_length=1, max_length=300)
    cuerpo: str = Field(..., min_length=1)
    inicio_en: datetime
    fin_en: datetime | None = None
    orden: int = 0
    activo: bool = True
    requiere_ack: bool = False
    materia_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    rol_destino: str | None = None

    model_config = ConfigDict(extra="forbid")


# ── Update ───────────────────────────────────────────────────────────────────


class AvisoUpdateSchema(BaseModel):
    """Request schema for updating an existing aviso.

    All fields are optional for partial updates.
    """

    alcance: AlcanceAviso | None = None
    severidad: SeveridadAviso | None = None
    titulo: str | None = Field(None, min_length=1, max_length=300)
    cuerpo: str | None = Field(None, min_length=1)
    inicio_en: datetime | None = None
    fin_en: datetime | None = None
    orden: int | None = None
    activo: bool | None = None
    requiere_ack: bool | None = None
    materia_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    rol_destino: str | None = None

    model_config = ConfigDict(extra="forbid")


# ── Response ─────────────────────────────────────────────────────────────────


class AvisoResponseSchema(BaseModel):
    """Full aviso response including acknowledgment status."""

    id: uuid.UUID
    alcance: AlcanceAviso
    severidad: SeveridadAviso
    titulo: str
    cuerpo: str
    inicio_en: datetime
    fin_en: datetime | None = None
    orden: int = 0
    activo: bool = True
    requiere_ack: bool = False
    confirmado: bool = False
    confirmado_at: datetime | None = None
    materia_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    rol_destino: str | None = None
    publicado_por: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class AvisoListSchema(BaseModel):
    """Summary fields for aviso list endpoint."""

    id: uuid.UUID
    alcance: AlcanceAviso
    severidad: SeveridadAviso
    titulo: str
    cuerpo: str
    inicio_en: datetime
    fin_en: datetime | None = None
    orden: int = 0
    activo: bool = True
    requiere_ack: bool = False
    confirmado: bool = False
    confirmado_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Confirmación ─────────────────────────────────────────────────────────────


class ConfirmacionResponseSchema(BaseModel):
    """Response after confirming aviso acknowledgment."""

    mensaje: str

    model_config = ConfigDict(extra="forbid")

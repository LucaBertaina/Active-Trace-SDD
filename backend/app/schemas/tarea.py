"""Pydantic schemas for the Tarea (internal task) domain.

All schemas enforce ``extra='forbid'`` (reject unknown fields) and
response schemas support ``from_attributes=True`` for ORM mapping.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoTarea


# ── Create ───────────────────────────────────────────────────────────────────


class TareaCreateSchema(BaseModel):
    """Request schema for creating a new tarea."""

    materia_id: uuid.UUID | None = None
    asignado_a: uuid.UUID
    descripcion: str = Field(..., min_length=1)
    contexto_id: uuid.UUID | None = None

    model_config = ConfigDict(extra="forbid")


# ── Update ───────────────────────────────────────────────────────────────────


class TareaUpdateSchema(BaseModel):
    """Request schema for updating an existing tarea.

    All fields are optional for partial updates.
    """

    asignado_a: uuid.UUID | None = None
    estado: EstadoTarea | None = None

    model_config = ConfigDict(extra="forbid")


# ── Response ─────────────────────────────────────────────────────────────────


class TareaResponseSchema(BaseModel):
    """Full tarea response with all fields."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    asignado_a: uuid.UUID
    asignado_por: uuid.UUID
    estado: EstadoTarea
    descripcion: str
    contexto_id: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class TareaDetalleSchema(BaseModel):
    """Full tarea response with comments list."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    asignado_a: uuid.UUID
    asignado_por: uuid.UUID
    estado: EstadoTarea
    descripcion: str
    contexto_id: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    comentarios: list["ComentarioTareaSchema"] = []

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class TareaListSchema(BaseModel):
    """Summary fields for tarea list endpoint."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    asignado_a: uuid.UUID
    asignado_por: uuid.UUID
    estado: EstadoTarea
    descripcion: str
    contexto_id: uuid.UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")


# ── Comentario ────────────────────────────────────────────────────────────────


class ComentarioCreateSchema(BaseModel):
    """Request schema for adding a comment to a tarea."""

    texto: str = Field(..., min_length=1)

    model_config = ConfigDict(extra="forbid")


class ComentarioTareaSchema(BaseModel):
    """Response schema for a comment."""

    id: uuid.UUID
    tarea_id: uuid.UUID
    autor_id: uuid.UUID
    texto: str
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, extra="forbid")

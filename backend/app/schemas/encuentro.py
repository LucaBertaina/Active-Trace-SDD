"""Pydantic v2 schemas for Encuentros (SlotEncuentro + InstanciaEncuentro).

Request schemas validate input with ``extra='forbid'``.
Response schemas enable ORM mode via ``from_attributes=True``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time

from pydantic import ConfigDict, Field
from pydantic.main import BaseModel

from app.models.enums import DiaSemana, EstadoEncuentro


# ══════════════════════════════════════════════════════════════════════════════
# SlotEncuentro
# ══════════════════════════════════════════════════════════════════════════════


class SlotEncuentroCreate(BaseModel):
    """Request schema for creating a new encuentro slot.

    For recurrent slots: set ``dia_semana``, ``fecha_inicio``, ``cant_semanas > 0``.
    For unique slots: set ``fecha_unica``, ``cant_semanas = 0``.
    """

    model_config = ConfigDict(extra="forbid")

    asignacion_id: uuid.UUID
    materia_id: uuid.UUID
    titulo: str = Field(max_length=200)
    hora: time
    dia_semana: DiaSemana | None = None
    fecha_inicio: date | None = None
    cant_semanas: int = 0
    fecha_unica: date | None = None
    meet_url: str | None = Field(default=None, max_length=500)
    vig_desde: datetime | None = None
    vig_hasta: datetime | None = None
    comentario: str | None = Field(default=None, max_length=1000)


class SlotEncuentroUpdate(BaseModel):
    """Request schema for updating a slot (partial update)."""

    model_config = ConfigDict(extra="forbid")

    titulo: str | None = Field(default=None, max_length=200)
    hora: time | None = None
    dia_semana: DiaSemana | None = None
    meet_url: str | None = Field(default=None, max_length=500)
    vig_desde: datetime | None = None
    vig_hasta: datetime | None = None
    comentario: str | None = Field(default=None, max_length=1000)


class SlotEncuentroResponse(BaseModel):
    """Response schema for SlotEncuentro."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    asignacion_id: uuid.UUID
    materia_id: uuid.UUID
    titulo: str
    hora: time
    dia_semana: DiaSemana | None = None
    fecha_inicio: date
    cant_semanas: int
    fecha_unica: date | None = None
    meet_url: str | None = None
    vig_desde: datetime
    vig_hasta: datetime | None = None
    comentario: str | None = None
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# InstanciaEncuentro
# ══════════════════════════════════════════════════════════════════════════════


class InstanciaEncuentroCreate(BaseModel):
    """Request schema for creating a standalone instance (without slot)."""

    model_config = ConfigDict(extra="forbid")

    slot_id: uuid.UUID | None = None
    materia_id: uuid.UUID
    fecha: date
    hora: time
    titulo: str = Field(max_length=200)
    estado: EstadoEncuentro = EstadoEncuentro.PROGRAMADO
    meet_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    comentario: str | None = Field(default=None, max_length=1000)


class InstanciaEncuentroUpdate(BaseModel):
    """Request schema for updating an instance (partial update)."""

    model_config = ConfigDict(extra="forbid")

    estado: EstadoEncuentro | None = None
    meet_url: str | None = Field(default=None, max_length=500)
    video_url: str | None = Field(default=None, max_length=500)
    comentario: str | None = Field(default=None, max_length=1000)


class InstanciaEncuentroResponse(BaseModel):
    """Response schema for InstanciaEncuentro."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    slot_id: uuid.UUID | None = None
    materia_id: uuid.UUID
    fecha: date
    hora: time
    titulo: str
    estado: EstadoEncuentro
    meet_url: str | None = None
    video_url: str | None = None
    comentario: str | None = None
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Composite
# ══════════════════════════════════════════════════════════════════════════════


class SlotConInstanciasResponse(BaseModel):
    """Composite response: a slot with its instances."""

    model_config = ConfigDict(from_attributes=True)

    slot: SlotEncuentroResponse
    instancias: list[InstanciaEncuentroResponse]


class SlotListFilters(BaseModel):
    """Filters for listing slots."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    include_deleted: bool = False


class InstanciaListFilters(BaseModel):
    """Filters for listing instances."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID | None = None
    slot_id: uuid.UUID | None = None
    estado: EstadoEncuentro | None = None


__all__ = [
    "SlotEncuentroCreate",
    "SlotEncuentroUpdate",
    "SlotEncuentroResponse",
    "InstanciaEncuentroCreate",
    "InstanciaEncuentroUpdate",
    "InstanciaEncuentroResponse",
    "SlotConInstanciasResponse",
    "SlotListFilters",
    "InstanciaListFilters",
]

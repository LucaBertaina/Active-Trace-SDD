"""Pydantic v2 schemas for Guardia.

Request schemas validate input with ``extra='forbid'``.
Response schemas enable ORM mode via ``from_attributes=True``.
"""

from __future__ import annotations

import uuid
from datetime import datetime, time

from pydantic import ConfigDict, Field
from pydantic.main import BaseModel

from app.models.enums import DiaSemana, EstadoGuardia


# ══════════════════════════════════════════════════════════════════════════════
# Guardia
# ══════════════════════════════════════════════════════════════════════════════


class GuardiaCreate(BaseModel):
    """Request schema for registering a new guardia."""

    model_config = ConfigDict(extra="forbid")

    asignacion_id: uuid.UUID
    materia_id: uuid.UUID
    carrera_id: uuid.UUID
    cohorte_id: uuid.UUID
    dia: DiaSemana
    horario: time
    estado: EstadoGuardia = EstadoGuardia.PENDIENTE
    comentarios: str | None = Field(default=None, max_length=1000)


class GuardiaUpdate(BaseModel):
    """Request schema for updating a guardia (partial update)."""

    model_config = ConfigDict(extra="forbid")

    estado: EstadoGuardia | None = None
    dia: DiaSemana | None = None
    horario: time | None = None
    comentarios: str | None = Field(default=None, max_length=1000)


class GuardiaResponse(BaseModel):
    """Response schema for Guardia."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    asignacion_id: uuid.UUID
    materia_id: uuid.UUID
    carrera_id: uuid.UUID
    cohorte_id: uuid.UUID
    dia: DiaSemana
    horario: time
    estado: EstadoGuardia
    comentarios: str | None = None
    created_at: datetime
    updated_at: datetime


class GuardiaListFilters(BaseModel):
    """Filters for listing guardias."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    dia: DiaSemana | None = None
    estado: EstadoGuardia | None = None


__all__ = [
    "GuardiaCreate",
    "GuardiaUpdate",
    "GuardiaResponse",
    "GuardiaListFilters",
]

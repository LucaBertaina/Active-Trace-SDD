"""Pydantic schemas for Asignacion — assignment of users to roles with academic scope.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# ══════════════════════════════════════════════════════════════════════════════
# Asignacion — Create
# ══════════════════════════════════════════════════════════════════════════════


class AsignacionCreate(BaseModel):
    """Request schema for creating an assignment."""

    model_config = ConfigDict(extra="forbid")

    usuario_id: uuid.UUID
    rol_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    comisiones: list[str] = Field(default_factory=list)
    responsable_id: uuid.UUID | None = None
    desde: date
    hasta: date | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Asignacion — Update
# ══════════════════════════════════════════════════════════════════════════════


class AsignacionUpdate(BaseModel):
    """Request schema for updating an assignment (partial)."""

    model_config = ConfigDict(extra="forbid")

    rol_id: uuid.UUID | None = None
    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    comisiones: list[str] | None = None
    responsable_id: uuid.UUID | None = None
    desde: date | None = None
    hasta: date | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Asignacion — Response
# ══════════════════════════════════════════════════════════════════════════════


class AsignacionResponse(BaseModel):
    """Response schema for an assignment, with computed `estado_vigencia`."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    rol_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    comisiones: list[str] = Field(default_factory=list)
    responsable_id: uuid.UUID | None = None
    desde: date
    hasta: date | None = None
    estado_vigencia: str | None = None  # "VIGENTE" or "VENCIDA" — computed by service
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Asignacion — Query Filters
# ══════════════════════════════════════════════════════════════════════════════


class AsignacionVigenciaFilter(BaseModel):
    """Query parameters for filtering assignments by validity."""

    model_config = ConfigDict(extra="forbid")

    vigente: bool | None = Field(
        default=None,
        description="Filter by válida (VIGENTE) or vencida (VENCIDA). "
                    "If None, returns all.",
    )
    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    rol_id: uuid.UUID | None = None
    usuario_id: uuid.UUID | None = None


__all__ = [
    "AsignacionCreate",
    "AsignacionUpdate",
    "AsignacionResponse",
    "AsignacionVigenciaFilter",
]

"""Pydantic v2 schemas for ProgramaMateria.

All request schemas use ``extra='forbid'`` to reject unknown fields.
All response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProgramaMateriaCreate(BaseModel):
    """Schema for creating a ProgramaMateria."""

    model_config = ConfigDict(extra="forbid")

    materia_id: uuid.UUID
    carrera_id: uuid.UUID
    cohorte_id: uuid.UUID
    titulo: str
    referencia_archivo: str | None = None


class ProgramaMateriaResponse(BaseModel):
    """Schema for ProgramaMateria response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    materia_id: uuid.UUID
    carrera_id: uuid.UUID
    cohorte_id: uuid.UUID
    titulo: str
    referencia_archivo: str | None = None
    cargado_at: datetime
    created_at: datetime | None = None
    deleted_at: datetime | None = None


__all__ = ["ProgramaMateriaCreate", "ProgramaMateriaResponse"]

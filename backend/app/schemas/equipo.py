"""Pydantic schemas for Equipo Docente — team-level assignment operations.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas use ``from_attributes=True`` for ORM serialization.
"""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ══════════════════════════════════════════════════════════════════════════════
# Equipo — Create (asignación masiva)
# ══════════════════════════════════════════════════════════════════════════════


class EquipoCreate(BaseModel):
    """Request schema for batch assignment creation."""

    model_config = ConfigDict(extra="forbid")

    usuario_ids: list[uuid.UUID] = Field(..., min_length=1)
    rol_id: uuid.UUID
    materia_id: uuid.UUID
    carrera_id: uuid.UUID
    cohorte_id: uuid.UUID
    comisiones: list[str] = Field(default_factory=list)
    responsable_id: uuid.UUID | None = None
    desde: date
    hasta: date | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Equipo — Clone
# ══════════════════════════════════════════════════════════════════════════════


class EquipoClonarRequest(BaseModel):
    """Request schema for cloning a team between cohorts."""

    model_config = ConfigDict(extra="forbid")

    origen_materia_id: uuid.UUID
    origen_carrera_id: uuid.UUID
    origen_cohorte_id: uuid.UUID
    destino_materia_id: uuid.UUID
    destino_carrera_id: uuid.UUID
    destino_cohorte_id: uuid.UUID
    nuevo_desde: date
    nuevo_hasta: date | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Equipo — Vigencia Update
# ══════════════════════════════════════════════════════════════════════════════


class EquipoVigenciaUpdate(BaseModel):
    """Request schema for updating validity dates of an entire team."""

    model_config = ConfigDict(extra="forbid")

    desde: date | None = None
    hasta: date | None = None

    @model_validator(mode="after")
    def validar_fechas(self) -> EquipoVigenciaUpdate:
        """Validate that ``desde`` <= ``hasta`` when both are provided."""
        if self.desde is not None and self.hasta is not None and self.desde > self.hasta:
            raise ValueError("'desde' must be before or equal to 'hasta'")
        return self


# ══════════════════════════════════════════════════════════════════════════════
# Equipo — Response types
# ══════════════════════════════════════════════════════════════════════════════


class EquipoResponse(BaseModel):
    """Response schema for a single team assignment with computed vigencia."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    usuario_nombre: str = ""
    usuario_apellidos: str = ""
    rol_id: uuid.UUID
    materia_id: uuid.UUID | None = None
    carrera_id: uuid.UUID | None = None
    cohorte_id: uuid.UUID | None = None
    comisiones: list[str] = Field(default_factory=list)
    responsable_id: uuid.UUID | None = None
    desde: date
    hasta: date | None = None
    estado_vigencia: str | None = None


class EquipoMasivaResponse(BaseModel):
    """Response schema for batch assignment creation."""

    model_config = ConfigDict(extra="forbid")

    creadas: int
    asignaciones: list[EquipoResponse]


class EquipoVigenciaResponse(BaseModel):
    """Response schema for vigencia update."""

    model_config = ConfigDict(extra="forbid")

    afectadas: int


class EquipoClonarResponse(BaseModel):
    """Response schema for team cloning."""

    model_config = ConfigDict(extra="forbid")

    clonadas: int
    asignaciones: list[EquipoResponse]


class EquipoExportResponse(BaseModel):
    """Dummy schema for documentation purposes — actual response is .xlsx binary."""

    model_config = ConfigDict(extra="forbid")


__all__ = [
    "EquipoCreate",
    "EquipoClonarRequest",
    "EquipoVigenciaUpdate",
    "EquipoResponse",
    "EquipoMasivaResponse",
    "EquipoVigenciaResponse",
    "EquipoClonarResponse",
    "EquipoExportResponse",
]

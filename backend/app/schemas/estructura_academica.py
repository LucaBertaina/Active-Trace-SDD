"""Pydantic schemas for academic structure — Carrera, Cohorte, Materia.

All schemas use ``extra='forbid'`` and ``from_attributes=True`` for safe
request validation and ORM response serialization.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ══════════════════════════════════════════════════════════════════════════════
# Estado
# ══════════════════════════════════════════════════════════════════════════════


class EstadoField(str):
    """String field that accepts 'ACTIVA' or 'INACTIVA'."""
    ...


# ══════════════════════════════════════════════════════════════════════════════
# Carrera
# ══════════════════════════════════════════════════════════════════════════════


class CarreraCreate(BaseModel):
    """Request schema for creating a Carrera."""

    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(..., max_length=20, description="Short program code, unique per tenant")
    nombre: str = Field(..., max_length=255, description="Full program name")
    estado: str | None = Field(default=None, description="Estado (defaults to ACTIVA)")


class CarreraUpdate(BaseModel):
    """Request schema for updating a Carrera (partial)."""

    model_config = ConfigDict(extra="forbid")

    codigo: str | None = Field(default=None, max_length=20)
    nombre: str | None = Field(default=None, max_length=255)
    estado: str | None = None


class CarreraResponse(BaseModel):
    """Response schema for a Carrera."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    codigo: str
    nombre: str
    estado: str
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Cohorte
# ══════════════════════════════════════════════════════════════════════════════


class CohorteCreate(BaseModel):
    """Request schema for creating a Cohorte."""

    model_config = ConfigDict(extra="forbid")

    carrera_id: uuid.UUID
    nombre: str = Field(..., max_length=50, description="Cohort name, unique per tenant+carrera")
    anio: int | None = Field(default=None, ge=1900, le=2150, description="Defaults to current year")
    vig_desde: date | None = Field(default=None, description="Defaults to Jan 1 of anio")
    vig_hasta: date | None = None
    estado: str | None = None


class CohorteUpdate(BaseModel):
    """Request schema for updating a Cohorte (partial)."""

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, max_length=50)
    anio: int | None = Field(default=None, ge=1900, le=2150)
    vig_desde: date | None = None
    vig_hasta: date | None = None
    estado: str | None = None


class CohorteResponse(BaseModel):
    """Response schema for a Cohorte."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    carrera_id: uuid.UUID
    nombre: str
    anio: int
    vig_desde: date
    vig_hasta: date | None
    estado: str
    activo: bool = False
    carrera_nombre: str = ""
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _set_activo(cls, data: Any) -> Any:
        if isinstance(data, dict):
            estado = data.get("estado", "INACTIVA")
            data["activo"] = estado == "ACTIVA"
        elif hasattr(data, "estado"):
            data.activo = data.estado == "ACTIVA"
        return data


# ══════════════════════════════════════════════════════════════════════════════
# Materia
# ══════════════════════════════════════════════════════════════════════════════


class MateriaCreate(BaseModel):
    """Request schema for creating a Materia."""

    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(..., max_length=20, description="Subject code, unique per tenant")
    nombre: str = Field(..., max_length=255, description="Full subject name")
    grupo_plus: str | None = Field(
        default=None, max_length=50,
        description="Plus salary group key (e.g. 'LABORATORIO')",
    )
    estado: str | None = None


class MateriaUpdate(BaseModel):
    """Request schema for updating a Materia (partial)."""

    model_config = ConfigDict(extra="forbid")

    codigo: str | None = Field(default=None, max_length=20)
    nombre: str | None = Field(default=None, max_length=255)
    grupo_plus: str | None = Field(
        default=None, max_length=50,
        description="Plus salary group key (nullable to clear)",
    )
    estado: str | None = None


class MateriaResponse(BaseModel):
    """Response schema for a Materia."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    codigo: str
    nombre: str
    grupo_plus: str | None
    estado: str
    created_at: datetime
    updated_at: datetime


__all__ = [
    "CarreraCreate",
    "CarreraUpdate",
    "CarreraResponse",
    "CohorteCreate",
    "CohorteUpdate",
    "CohorteResponse",
    "MateriaCreate",
    "MateriaUpdate",
    "MateriaResponse",
]

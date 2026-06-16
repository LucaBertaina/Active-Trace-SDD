"""Pydantic schemas for SalarioPlus — additional salary per group+role.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas enable ORM mode via ``from_attributes=True``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SalarioPlusCreate(BaseModel):
    """Request schema for creating a new plus salary record."""

    model_config = ConfigDict(extra="forbid")

    grupo: str = Field(
        ..., max_length=50,
        description="Group key (e.g. 'LABORATORIO', 'TRABAJO_FINAL')",
    )
    rol: str = Field(
        ..., max_length=50,
        description="Role name (e.g. 'PROFESOR', 'TUTOR')",
    )
    descripcion: str | None = Field(
        default=None, description="Optional human-readable description",
    )
    monto: Decimal = Field(
        ..., decimal_places=2,
        description="Additional amount per comision",
    )
    desde: date = Field(..., description="Start date of validity")
    hasta: date | None = Field(
        default=None, description="End date of validity (NULL = open-ended)",
    )


class SalarioPlusUpdate(BaseModel):
    """Request schema for updating an existing plus salary (partial)."""

    model_config = ConfigDict(extra="forbid")

    grupo: str | None = Field(default=None, max_length=50)
    rol: str | None = Field(default=None, max_length=50)
    descripcion: str | None = None
    monto: Decimal | None = Field(default=None, decimal_places=2)
    desde: date | None = None
    hasta: date | None = None

    # Explicit null sentinel for descripcion
    _clear_descripcion: bool | None = None


class SalarioPlusResponse(BaseModel):
    """Response schema for a plus salary record."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    grupo: str
    rol: str
    descripcion: str | None
    monto: Decimal
    desde: date
    hasta: date | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None


__all__ = [
    "SalarioPlusCreate",
    "SalarioPlusUpdate",
    "SalarioPlusResponse",
]

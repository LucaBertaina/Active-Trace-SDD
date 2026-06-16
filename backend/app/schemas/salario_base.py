"""Pydantic schemas for SalarioBase — base salary configuration.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas enable ORM mode via ``from_attributes=True``.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SalarioBaseCreate(BaseModel):
    """Request schema for creating a new base salary record."""

    model_config = ConfigDict(extra="forbid")

    rol: str = Field(
        ..., max_length=50,
        description="Role name (e.g. 'PROFESOR', 'TUTOR')",
    )
    monto: Decimal = Field(
        ..., decimal_places=2,
        description="Monthly base amount in local currency",
    )
    desde: date = Field(..., description="Start date of validity")
    hasta: date | None = Field(
        default=None, description="End date of validity (NULL = open-ended)",
    )


class SalarioBaseUpdate(BaseModel):
    """Request schema for updating an existing base salary (partial)."""

    model_config = ConfigDict(extra="forbid")

    rol: str | None = Field(default=None, max_length=50)
    monto: Decimal | None = Field(default=None, decimal_places=2)
    desde: date | None = None
    hasta: date | None = None


class SalarioBaseResponse(BaseModel):
    """Response schema for a base salary record."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    rol: str
    monto: Decimal
    desde: date
    hasta: date | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None


__all__ = [
    "SalarioBaseCreate",
    "SalarioBaseUpdate",
    "SalarioBaseResponse",
]

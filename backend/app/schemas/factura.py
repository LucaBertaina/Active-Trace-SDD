"""Pydantic schemas for Factura — invoice records.

All request schemas use ``extra='forbid'`` to reject unknown fields.
Response schemas enable ORM mode via ``from_attributes=True``.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoFactura


# ══════════════════════════════════════════════════════════════════════════════
# Request schemas
# ══════════════════════════════════════════════════════════════════════════════


class FacturaCreate(BaseModel):
    """Request schema for creating a new invoice."""

    model_config = ConfigDict(extra="forbid")

    usuario_id: uuid.UUID = Field(
        ..., description="UUID of the facturante docente",
    )
    periodo: str = Field(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Period in YYYY-MM format",
    )
    detalle: str = Field(
        ..., min_length=1, max_length=2000,
        description="Free-text description of the invoice",
    )
    referencia_archivo: str | None = Field(
        default=None, max_length=255,
        description="Optional filename or reference to uploaded file",
    )
    tamano_kb: Decimal | None = Field(
        default=None, decimal_places=2,
        description="Optional file size in kilobytes",
    )


class FacturaEstadoUpdate(BaseModel):
    """Request schema for updating factura estado."""

    model_config = ConfigDict(extra="forbid")

    estado: EstadoFactura = Field(
        ..., description="New estado (only Pendiente→Abonada allowed)",
    )


class FacturaFilterParams(BaseModel):
    """Query parameters for listing facturas."""

    model_config = ConfigDict(extra="forbid")

    usuario_id: uuid.UUID | None = None
    periodo: str | None = Field(
        default=None,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
    )
    estado: EstadoFactura | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


# ══════════════════════════════════════════════════════════════════════════════
# Response schemas
# ══════════════════════════════════════════════════════════════════════════════


class FacturaResponse(BaseModel):
    """Response schema for a single factura record."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    usuario_id: uuid.UUID
    periodo: str
    detalle: str
    referencia_archivo: str | None
    tamano_kb: Decimal | None
    estado: EstadoFactura
    cargada_at: datetime
    abonada_at: datetime | None
    created_at: datetime
    updated_at: datetime


__all__ = [
    "FacturaCreate",
    "FacturaEstadoUpdate",
    "FacturaFilterParams",
    "FacturaResponse",
]

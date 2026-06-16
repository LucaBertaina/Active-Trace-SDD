"""Pydantic schemas for Liquidacion — payroll settlement.

Includes preview response (with KPIs), calculation request, filter params,
and the full response schema.

All schemas use ``extra='forbid'``. Response schemas enable ORM mode.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoLiquidacion


# ══════════════════════════════════════════════════════════════════════════════
# Request schemas
# ══════════════════════════════════════════════════════════════════════════════


class LiquidacionCalcularRequest(BaseModel):
    """Request to calculate and persist a liquidacion for a cohorte+periodo."""

    model_config = ConfigDict(extra="forbid")

    cohorte_id: uuid.UUID
    periodo: str = Field(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Period in YYYY-MM format",
    )


class LiquidacionFilterParams(BaseModel):
    """Query parameters for listing liquidaciones."""

    model_config = ConfigDict(extra="forbid")

    cohorte_id: uuid.UUID | None = None
    periodo: str | None = Field(
        default=None,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
    )
    estado: EstadoLiquidacion | None = None
    usuario_id: uuid.UUID | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


# ══════════════════════════════════════════════════════════════════════════════
# Preview / Calculation result schemas
# ══════════════════════════════════════════════════════════════════════════════


class LiquidacionPreviewItem(BaseModel):
    """Single docente item in a liquidacion preview."""

    model_config = ConfigDict(extra="forbid")

    usuario_id: uuid.UUID
    rol: str
    comisiones_detalle: list[dict] = Field(
        default_factory=list,
        description="List of comision details with grupo_plus and monto",
    )
    monto_base: Decimal
    monto_plus: Decimal
    total: Decimal
    es_nexo: bool
    excluido_por_factura: bool


class KPIResult(BaseModel):
    """KPI aggregation for a liquidacion preview or result."""

    model_config = ConfigDict(extra="forbid")

    total_sin_factura: Decimal = Field(
        ..., description="Sum of totals for non-facturante docentes",
    )
    total_con_factura: Decimal = Field(
        ..., description="Sum of totals for facturante docentes (always 0 in liquidacion)",
    )
    cantidad_docentes: int
    cantidad_nexos: int
    cantidad_excluidos_por_factura: int


class LiquidacionPreviewResponse(BaseModel):
    """Preview response — calculated in memory, not persisted."""

    model_config = ConfigDict(extra="forbid")

    cohorte_id: uuid.UUID
    periodo: str
    items: list[LiquidacionPreviewItem]
    kpis: KPIResult


# ══════════════════════════════════════════════════════════════════════════════
# Response schemas (ORM-backed)
# ══════════════════════════════════════════════════════════════════════════════


class LiquidacionResponse(BaseModel):
    """Response schema for a single liquidacion record."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    cohorte_id: uuid.UUID
    periodo: str
    usuario_id: uuid.UUID
    rol: str
    comisiones: list
    monto_base: Decimal
    monto_plus: Decimal
    total: Decimal
    es_nexo: bool
    excluido_por_factura: bool
    estado: EstadoLiquidacion
    created_at: datetime
    updated_at: datetime


class LiquidacionDetailResponse(BaseModel):
    """Detail response with additional metadata."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    cohorte_id: uuid.UUID
    periodo: str
    usuario_id: uuid.UUID
    rol: str
    comisiones: list
    monto_base: Decimal
    monto_plus: Decimal
    total: Decimal
    es_nexo: bool
    excluido_por_factura: bool
    estado: EstadoLiquidacion
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None


class LiquidacionListResponse(BaseModel):
    """Paginated list of liquidaciones with KPIs."""

    model_config = ConfigDict(extra="forbid")

    items: list[LiquidacionResponse]
    kpis: KPIResult
    total: int
    limit: int
    offset: int


__all__ = [
    "KPIResult",
    "LiquidacionCalcularRequest",
    "LiquidacionDetailResponse",
    "LiquidacionFilterParams",
    "LiquidacionListResponse",
    "LiquidacionPreviewItem",
    "LiquidacionPreviewResponse",
    "LiquidacionResponse",
]

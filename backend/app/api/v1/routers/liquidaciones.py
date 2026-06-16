"""Router de Liquidaciones — payroll settlement lifecycle.

Endpoints under ``/api/v1/liquidaciones/*``, all protected with
``liquidaciones:*`` permissions per D7.

Sigue Clean Architecture: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.models.enums import EstadoLiquidacion
from app.schemas.auth import CurrentUser
from app.schemas.liquidacion import (
    KPIResult,
    LiquidacionCalcularRequest,
    LiquidacionDetailResponse,
    LiquidacionFilterParams,
    LiquidacionListResponse,
    LiquidacionPreviewItem,
    LiquidacionPreviewResponse,
    LiquidacionResponse,
)
from app.services.liquidacion_service import LiquidacionService

liquidaciones_router = APIRouter(prefix="/liquidaciones", tags=["Liquidaciones"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> LiquidacionService:
    """Factory dependency for ``LiquidacionService``."""
    return LiquidacionService(
        db=db,
        tenant_id=current_user.tenant_id,
        actor_id=current_user.id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /preview — Preview calculation (no persist)
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.get(
    "/preview",
    response_model=LiquidacionPreviewResponse,
)
async def preview(
    cohorte_id: uuid.UUID = Query(..., description="Cohorte UUID"),
    periodo: str = Query(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Period in YYYY-MM format",
    ),
    _: None = Depends(require_permission("liquidaciones:ver")),
    service: LiquidacionService = Depends(_get_service),
):
    """Calculate liquidacion in memory without persisting.

    Returns preview items and KPI aggregation for FINANZAS review.
    """
    items, kpis = await service.calcular_preview(
        cohorte_id=cohorte_id,
        periodo=periodo,
    )

    return LiquidacionPreviewResponse(
        cohorte_id=cohorte_id,
        periodo=periodo,
        items=[LiquidacionPreviewItem(**item) for item in items],
        kpis=KPIResult(**kpis),
    )


# ══════════════════════════════════════════════════════════════════════════════
# POST /calcular — Calculate and persist
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.post(
    "/calcular",
    response_model=LiquidacionPreviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def calcular(
    body: LiquidacionCalcularRequest,
    _: None = Depends(require_permission("liquidaciones:calcular")),
    service: LiquidacionService = Depends(_get_service),
):
    """Calculate and persist liquidacion records in ``ABIERTA`` state.

    If liquidaciones already exist for this cohorte+periodo, they are
    soft-deleted and replaced with the new calculation.
    """
    try:
        created, kpis = await service.calcular_y_persistir(
            cohorte_id=body.cohorte_id,
            periodo=body.periodo,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    items = [
        LiquidacionPreviewItem(
            usuario_id=liq.usuario_id,
            rol=liq.rol,
            comisiones_detalle=liq.comisiones,
            monto_base=liq.monto_base,
            monto_plus=liq.monto_plus,
            total=liq.total,
            es_nexo=liq.es_nexo,
            excluido_por_factura=liq.excluido_por_factura,
        )
        for liq in created
    ]

    return LiquidacionPreviewResponse(
        cohorte_id=body.cohorte_id,
        periodo=body.periodo,
        items=items,
        kpis=KPIResult(**kpis),
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET / — List with filters
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.get(
    "/",
    response_model=LiquidacionListResponse,
)
async def listar_liquidaciones(
    filters: LiquidacionFilterParams = Depends(),
    _: None = Depends(require_permission("liquidaciones:ver")),
    service: LiquidacionService = Depends(_get_service),
):
    """Return paginated list of liquidaciones with optional filters.

    Also returns aggregated KPIs for the filtered result set.
    """
    items, total = await service.listar(
        cohorte_id=filters.cohorte_id,
        periodo=filters.periodo,
        estado=filters.estado,
        usuario_id=filters.usuario_id,
        limit=filters.limit,
        offset=filters.offset,
    )

    # Compute KPIs from the returned items
    kpis = _compute_kpis(items)

    return LiquidacionListResponse(
        items=[LiquidacionResponse.model_validate(liq) for liq in items],
        kpis=kpis,
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )


def _compute_kpis(items: list) -> KPIResult:
    """Aggregate KPIResult from a list of Liquidacion ORM instances."""
    total_sin_factura = Decimal("0")
    total_con_factura = Decimal("0")
    cantidad_docentes = len(items)
    cantidad_nexos = 0
    cantidad_excluidos = 0

    for liq in items:
        if liq.es_nexo:
            cantidad_nexos += 1
        if liq.excluido_por_factura:
            cantidad_excluidos += 1
            total_con_factura += liq.total
        else:
            total_sin_factura += liq.total

    return KPIResult(
        total_sin_factura=total_sin_factura,
        total_con_factura=total_con_factura,
        cantidad_docentes=cantidad_docentes,
        cantidad_nexos=cantidad_nexos,
        cantidad_excluidos_por_factura=cantidad_excluidos,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /{id} — Get single liquidacion
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.get(
    "/{liquidacion_id}",
    response_model=LiquidacionDetailResponse,
)
async def obtener_liquidacion(
    liquidacion_id: uuid.UUID,
    _: None = Depends(require_permission("liquidaciones:ver")),
    service: LiquidacionService = Depends(_get_service),
):
    """Return a single liquidacion by id."""
    liq = await service.obtener(liquidacion_id)
    if liq is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Liquidacion not found",
        )
    return LiquidacionDetailResponse.model_validate(liq)


# ══════════════════════════════════════════════════════════════════════════════
# POST /{id}/cerrar — Close liquidacion (Abierta → Cerrada)
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.post(
    "/{liquidacion_id}/cerrar",
    response_model=LiquidacionResponse,
)
async def cerrar_liquidacion(
    liquidacion_id: uuid.UUID,
    _: None = Depends(require_permission("liquidaciones:cerrar")),
    service: LiquidacionService = Depends(_get_service),
):
    """Close a liquidacion: transition ``ABIERTA → CERRADA``.

    Once closed, a liquidacion is immutable (rejects further changes).
    """
    try:
        liq = await service.cerrar(liquidacion_id)
    except ValueError as exc:
        # Check if it's a "not found" or "already closed" scenario
        if "not found" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return LiquidacionResponse.model_validate(liq)


# ══════════════════════════════════════════════════════════════════════════════
# GET /exportar — CSV export
# ══════════════════════════════════════════════════════════════════════════════


@liquidaciones_router.get("/exportar")
async def exportar_liquidaciones_csv(
    cohorte_id: uuid.UUID = Query(..., description="Cohorte UUID"),
    periodo: str = Query(
        ...,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Period in YYYY-MM format",
    ),
    _: None = Depends(require_permission("liquidaciones:exportar")),
    service: LiquidacionService = Depends(_get_service),
):
    """Export liquidaciones for a cohorte+periodo as CSV.

    Returns a downloadable CSV file.
    """
    csv_content = await service.exportar_csv(
        cohorte_id=cohorte_id,
        periodo=periodo,
    )

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=liquidaciones_{periodo}.csv",
        },
    )

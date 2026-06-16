"""Router de Facturas — invoice management for facturante docentes.

Endpoints under ``/api/v1/facturas/*``, all protected with
``liquidaciones:gestionar-facturas`` per D7.

Sigue Clean Architecture: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.models.enums import EstadoFactura
from app.schemas.auth import CurrentUser
from app.schemas.factura import (
    FacturaCreate,
    FacturaEstadoUpdate,
    FacturaFilterParams,
    FacturaResponse,
)
from app.services.factura_service import FacturaService

facturas_router = APIRouter(prefix="/facturas", tags=["Facturas"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> FacturaService:
    """Factory dependency for ``FacturaService``."""
    return FacturaService(
        db=db,
        tenant_id=current_user.tenant_id,
        actor_id=current_user.id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET / — List facturas with filters
# ══════════════════════════════════════════════════════════════════════════════


@facturas_router.get(
    "/",
    response_model=list[FacturaResponse],
)
async def listar_facturas(
    usuario_id: uuid.UUID | None = Query(
        default=None, description="Filter by docente UUID",
    ),
    periodo: str | None = Query(
        default=None,
        pattern=r"^\d{4}-(0[1-9]|1[0-2])$",
        description="Filter by period (YYYY-MM)",
    ),
    estado: EstadoFactura | None = Query(
        default=None, description="Filter by estado (Pendiente/Abonada)",
    ),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    _: None = Depends(require_permission("liquidaciones:gestionar-facturas")),
    service: FacturaService = Depends(_get_service),
):
    """Return paginated list of facturas with optional filters."""
    items = await service.listar(
        usuario_id=usuario_id,
        periodo=periodo,
        estado=estado,
        limit=limit,
        offset=offset,
    )
    return [FacturaResponse.model_validate(f) for f in items]


# ══════════════════════════════════════════════════════════════════════════════
# GET /{id} — Get single factura
# ══════════════════════════════════════════════════════════════════════════════


@facturas_router.get(
    "/{factura_id}",
    response_model=FacturaResponse,
)
async def obtener_factura(
    factura_id: uuid.UUID,
    _: None = Depends(require_permission("liquidaciones:gestionar-facturas")),
    service: FacturaService = Depends(_get_service),
):
    """Return a single factura by id."""
    factura = await service.obtener(factura_id)
    if factura is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Factura not found",
        )
    return FacturaResponse.model_validate(factura)


# ══════════════════════════════════════════════════════════════════════════════
# POST / — Create factura
# ══════════════════════════════════════════════════════════════════════════════


@facturas_router.post(
    "/",
    response_model=FacturaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_factura(
    body: FacturaCreate,
    _: None = Depends(require_permission("liquidaciones:gestionar-facturas")),
    service: FacturaService = Depends(_get_service),
):
    """Create a new factura for a facturante docente.

    Validates that the referenced user exists and is a facturante.
    """
    try:
        factura = await service.crear(body)
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return FacturaResponse.model_validate(factura)


# ══════════════════════════════════════════════════════════════════════════════
# PATCH /{id}/estado — Update factura estado
# ══════════════════════════════════════════════════════════════════════════════


@facturas_router.patch(
    "/{factura_id}/estado",
    response_model=FacturaResponse,
)
async def cambiar_estado_factura(
    factura_id: uuid.UUID,
    body: FacturaEstadoUpdate,
    _: None = Depends(require_permission("liquidaciones:gestionar-facturas")),
    service: FacturaService = Depends(_get_service),
):
    """Transition a factura from ``PENDIENTE`` → ``ABONADA``.

    Only ``PENDIENTE → ABONADA`` transition is allowed.
    Reverse transition or invalid transition is rejected with 409.
    """
    try:
        factura = await service.cambiar_estado(factura_id, body.estado)
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return FacturaResponse.model_validate(factura)

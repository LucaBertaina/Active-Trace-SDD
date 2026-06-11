"""Router de comunicaciones — endpoints para preview, envío, aprobación y
cancelación de comunicaciones masivas.

Todos los endpoints requieren autenticación y permisos específicos.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.repositories.tenant import TenantRepository
from app.schemas.auth import CurrentUser
from app.schemas.comunicacion import (
    AprobarLoteResponse,
    CancelarResponse,
    ComunicacionEnviarRequest,
    ComunicacionEnviarResponse,
    ComunicacionLoteDetailResponse,
    ComunicacionLoteItem,
    ComunicacionLoteListResponse,
    ComunicacionPreviewRequest,
    ComunicacionPreviewResponse,
    ComunicacionPreviewItem,
    RechazarLoteResponse,
)
from app.services.comunicacion_service import ComunicacionService

router = APIRouter(prefix="/comunicaciones", tags=["comunicaciones"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> ComunicacionService:
    """Dependency factory for ComunicacionService."""
    return ComunicacionService(db, tenant_id=current_user.tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# Preview
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/preview", response_model=ComunicacionPreviewResponse)
async def preview_comunicacion(
    request: ComunicacionPreviewRequest,
    _: None = Depends(require_permission("comunicacion:enviar")),
    service: ComunicacionService = Depends(_get_service),
) -> ComunicacionPreviewResponse:
    """Preview a communication with template substitution (no persistence)."""
    previews_data = await service.preview(
        asunto_template=request.asunto_template,
        cuerpo_template=request.cuerpo_template,
        destinatarios=[
            {"entrada_padron_id": d.entrada_padron_id, "template_vars": d.template_vars}
            for d in request.destinatarios
        ],
    )
    return ComunicacionPreviewResponse(
        previews=[
            ComunicacionPreviewItem(**p) for p in previews_data
        ],
    )


# ══════════════════════════════════════════════════════════════════════════════
# Enqueue
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/enviar",
    response_model=ComunicacionEnviarResponse,
    status_code=status.HTTP_201_CREATED,
)
async def enqueue_comunicacion(
    request: ComunicacionEnviarRequest,
    _: None = Depends(require_permission("comunicacion:enviar")),
    service: ComunicacionService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> ComunicacionEnviarResponse:
    """Enqueue a mass communication for multiple recipients."""
    # Fetch tenant flag
    tenant_repo = TenantRepository(service.session)
    tenant = await tenant_repo.get(current_user.tenant_id)
    requiere_aprobacion = tenant.requiere_aprobacion_masiva if tenant else False

    result = await service.enqueue(
        materia_id=request.materia_id,
        entrada_padron_ids=request.entrada_padron_ids,
        asunto_template=request.asunto_template,
        cuerpo_template=request.cuerpo_template,
        template_vars_defaults=request.template_vars_defaults,
        usuario_id=current_user.id,
        requiere_aprobacion=requiere_aprobacion,
    )
    return ComunicacionEnviarResponse(**result)


# ══════════════════════════════════════════════════════════════════════════════
# Cancel individual
# ══════════════════════════════════════════════════════════════════════════════


@router.patch("/{id}/cancelar", response_model=CancelarResponse)
async def cancelar_comunicacion(
    id: uuid.UUID,
    _: None = Depends(require_permission("comunicacion:enviar")),
    service: ComunicacionService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> CancelarResponse:
    """Cancel an individual Pendiente communication."""
    try:
        entity = await service.cancelar(
            comunicacion_id=id, usuario_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Communication not found",
        )
    return CancelarResponse(id=entity.id, estado=entity.estado)


# ══════════════════════════════════════════════════════════════════════════════
# Lotes
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/lotes", response_model=ComunicacionLoteListResponse)
async def listar_lotes(
    _: None = Depends(require_permission("comunicacion:enviar")),
    service: ComunicacionService = Depends(_get_service),
) -> ComunicacionLoteListResponse:
    """List all lote summaries for the current tenant."""
    lotes_data = await service.listar_lotes()
    return ComunicacionLoteListResponse(
        lotes=[ComunicacionLoteItem(**l) for l in lotes_data],
    )


@router.get("/lotes/{lote_id}", response_model=ComunicacionLoteDetailResponse)
async def obtener_lote(
    lote_id: uuid.UUID,
    _: None = Depends(require_permission("comunicacion:enviar")),
    service: ComunicacionService = Depends(_get_service),
) -> ComunicacionLoteDetailResponse:
    """Get detailed view of a specific lote."""
    detail = await service.obtener_lote(lote_id)
    return ComunicacionLoteDetailResponse(**detail)


# ══════════════════════════════════════════════════════════════════════════════
# Approve / Reject
# ══════════════════════════════════════════════════════════════════════════════


@router.patch(
    "/lotes/{lote_id}/aprobar",
    response_model=AprobarLoteResponse,
)
async def aprobar_lote(
    lote_id: uuid.UUID,
    _: None = Depends(require_permission("comunicacion:aprobar")),
    service: ComunicacionService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> AprobarLoteResponse:
    """Approve all pending communications in a lote."""
    count = await service.aprobar_lote(
        lote_id=lote_id, aprobador_id=current_user.id,
    )
    return AprobarLoteResponse(aprobados=count)


@router.patch(
    "/lotes/{lote_id}/rechazar",
    response_model=RechazarLoteResponse,
)
async def rechazar_lote(
    lote_id: uuid.UUID,
    _: None = Depends(require_permission("comunicacion:aprobar")),
    service: ComunicacionService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> RechazarLoteResponse:
    """Reject all pending communications in a lote."""
    count = await service.rechazar_lote(
        lote_id=lote_id, usuario_id=current_user.id,
    )
    return RechazarLoteResponse(rechazados=count)

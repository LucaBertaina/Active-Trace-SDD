"""Router de avisos — endpoints para el tablón de avisos interno.

Todos los endpoints requieren autenticación JWT. Los endpoints de
publicación/actualización/eliminación requieren permiso ``avisos:publicar``.
El endpoint de confirmación requiere permiso ``avisos:confirmar``.
La lista y obtención de avisos visibles no requieren permiso específico
— solo autenticación.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.aviso import (
    AvisoCreateSchema,
    AvisoListSchema,
    AvisoResponseSchema,
    AvisoUpdateSchema,
    ConfirmacionResponseSchema,
)
from app.services.aviso_service import AvisoService

router = APIRouter(prefix="/avisos", tags=["avisos"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> AvisoService:
    """Dependency factory for AvisoService."""
    return AvisoService(db, tenant_id=current_user.tenant_id, usuario_actual=current_user.id)


# ══════════════════════════════════════════════════════════════════════════════
# GET /avisos — list visible avisos
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/", response_model=list[AvisoListSchema])
async def listar_avisos(
    service: AvisoService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[AvisoListSchema]:
    """List avisos visible to the current user.

    Returns notices filtered by the user's roles, materias, and cohortes.
    No specific permission required — only authentication.
    """
    # Extract user context for visibility filtering
    # Note: current_user.roles is list[str]; materia_ids and cohorte_ids
    # come from the user's assignments (simplified as empty lists for now)
    avisos_data = await service.listar_visibles(
        usuario_id=current_user.id,
        roles=list(current_user.roles),
        materia_ids=[],
        cohorte_ids=[],
    )
    return [AvisoListSchema(**a) for a in avisos_data]


# ══════════════════════════════════════════════════════════════════════════════
# GET /avisos/{id} — get single aviso
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/{id}", response_model=AvisoResponseSchema)
async def obtener_aviso(
    id: uuid.UUID,
    service: AvisoService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> AvisoResponseSchema:
    """Get a single aviso by ID with acknowledgment status."""
    aviso_data = await service.obtener(
        id,
        incluir_ack_usuario_id=current_user.id,
    )
    if aviso_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aviso no encontrado",
        )
    return AvisoResponseSchema(**aviso_data)


# ══════════════════════════════════════════════════════════════════════════════
# POST /avisos — publish aviso
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/",
    response_model=AvisoResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def publicar_aviso(
    request: AvisoCreateSchema,
    _: None = Depends(require_permission("avisos:publicar")),
    service: AvisoService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> AvisoResponseSchema:
    """Publish a new aviso.

    Requires ``avisos:publicar`` permission.
    """
    try:
        aviso = await service.publicar(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return AvisoResponseSchema(
        id=aviso.id,
        alcance=aviso.alcance,
        severidad=aviso.severidad,
        titulo=aviso.titulo,
        cuerpo=aviso.cuerpo,
        inicio_en=aviso.inicio_en,
        fin_en=aviso.fin_en,
        orden=aviso.orden,
        activo=aviso.activo,
        requiere_ack=aviso.requiere_ack,
        confirmado=False,
        confirmado_at=None,
        publicado_por=aviso.publicado_por,
        created_at=aviso.created_at,
        updated_at=aviso.updated_at,
    )


# ══════════════════════════════════════════════════════════════════════════════
# PUT /avisos/{id} — update aviso
# ══════════════════════════════════════════════════════════════════════════════


@router.put("/{id}", response_model=AvisoResponseSchema)
async def actualizar_aviso(
    id: uuid.UUID,
    request: AvisoUpdateSchema,
    _: None = Depends(require_permission("avisos:publicar")),
    service: AvisoService = Depends(_get_service),
) -> AvisoResponseSchema:
    """Update an existing aviso.

    Requires ``avisos:publicar`` permission.
    """
    try:
        aviso = await service.actualizar(id, request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if aviso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aviso no encontrado",
        )

    return AvisoResponseSchema(
        id=aviso.id,
        alcance=aviso.alcance,
        severidad=aviso.severidad,
        titulo=aviso.titulo,
        cuerpo=aviso.cuerpo,
        inicio_en=aviso.inicio_en,
        fin_en=aviso.fin_en,
        orden=aviso.orden,
        activo=aviso.activo,
        requiere_ack=aviso.requiere_ack,
        confirmado=False,
        confirmado_at=None,
        publicado_por=aviso.publicado_por,
        created_at=aviso.created_at,
        updated_at=aviso.updated_at,
    )


# ══════════════════════════════════════════════════════════════════════════════
# DELETE /avisos/{id} — soft-delete aviso
# ══════════════════════════════════════════════════════════════════════════════


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_aviso(
    id: uuid.UUID,
    _: None = Depends(require_permission("avisos:publicar")),
    service: AvisoService = Depends(_get_service),
) -> None:
    """Soft-delete an aviso.

    Requires ``avisos:publicar`` permission.
    Returns 204 with no content.
    """
    deleted = await service.eliminar(id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aviso no encontrado",
        )


# ══════════════════════════════════════════════════════════════════════════════
# POST /avisos/{id}/confirmar — confirm acknowledgment
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/{id}/confirmar", response_model=ConfirmacionResponseSchema)
async def confirmar_aviso(
    id: uuid.UUID,
    _: None = Depends(require_permission("avisos:confirmar")),
    service: AvisoService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> ConfirmacionResponseSchema:
    """Confirm acknowledgment of an aviso.

    Requires ``avisos:confirmar`` permission.
    Idempotent — calling multiple times returns 200 without error.
    """
    try:
        result = await service.confirmar_lectura(id, current_user.id)
    except ValueError as exc:
        msg = str(exc)
        if "no encontrado" in msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=msg,
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg,
        ) from exc

    return ConfirmacionResponseSchema(mensaje=result["mensaje"])

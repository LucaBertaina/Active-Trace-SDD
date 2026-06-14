"""Router de guardias — endpoints para registro y gestión de guardias.

Los endpoints de escritura requieren ``guardias:registrar``.
La lectura de guardias propias usa ``guardias:registrar`` con ownership check.
"""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.models.enums import DiaSemana, EstadoGuardia
from app.schemas.auth import CurrentUser
from app.schemas.guardia import (
    GuardiaCreate,
    GuardiaResponse,
    GuardiaUpdate,
)
from app.services.guardia_service import GuardiaService
from app.services.permiso_service import check_permission, resolve_effective_permissions

router = APIRouter(prefix="/guardias", tags=["guardias"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> GuardiaService:
    return GuardiaService(db, tenant_id=current_user.tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _is_coordinador_global(db: AsyncSession, current_user: CurrentUser) -> bool:
    """Check if the current user has global-scope guardias:registrar.

    Uses the user's role names from the JWT token to determine if
    they should see all guardias or only their own.
    """
    roles = current_user.roles or []
    return "COORDINADOR" in roles or "ADMIN" in roles


# ══════════════════════════════════════════════════════════════════════════════
# Endpoints
# ══════════════════════════════════════════════════════════════════════════════


@router.post("", response_model=GuardiaResponse, status_code=status.HTTP_201_CREATED)
async def registrar_guardia(
    data: GuardiaCreate,
    _: None = Depends(require_permission("guardias:registrar")),
    service: GuardiaService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Register a new guardia."""
    guardia = await service.registrar_guardia(data, actor_id=current_user.id)
    return GuardiaResponse.model_validate(guardia)


@router.get("", response_model=list[GuardiaResponse])
async def listar_guardias(
    materia_id: uuid.UUID | None = Query(default=None),
    carrera_id: uuid.UUID | None = Query(default=None),
    cohorte_id: uuid.UUID | None = Query(default=None),
    dia: DiaSemana | None = Query(default=None),
    estado: EstadoGuardia | None = Query(default=None),
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _: None = Depends(require_permission("guardias:registrar")),
    service: GuardiaService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List guardias.

    If the user has global alcance (COORDINADOR/ADMIN), returns all
    guardias in the tenant with optional filters.

    Otherwise, returns only the user's own guardias.
    """
    is_coordinador = await _is_coordinador_global(db, current_user)

    if is_coordinador or "ADMIN" in current_user.roles:
        guardias = await service.listar_guardias_global(
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=dia,
            estado=estado,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            limit=limit,
            offset=offset,
        )
    else:
        # Own guardias only — need to find user's asignacion_ids
        from app.repositories.asignacion_repository import AsignacionRepository

        asig_repo = AsignacionRepository(db, tenant_id=current_user.tenant_id)
        asignaciones = await asig_repo.get_many(
            filters={"usuario_id": current_user.id},
        )
        asig_ids = [a.id for a in asignaciones]
        guardias = []
        for asig_id in asig_ids:
            user_guardias = await service.listar_guardias_propias(
                asignacion_id=asig_id,
                materia_id=materia_id,
                estado=estado,
                dia=dia,
            )
            guardias.extend(user_guardias)

    return [GuardiaResponse.model_validate(g) for g in guardias]


@router.get("/{guardia_id}", response_model=GuardiaResponse)
async def obtener_guardia(
    guardia_id: uuid.UUID,
    _: None = Depends(require_permission("guardias:registrar")),
    service: GuardiaService = Depends(_get_service),
):
    """Get a single guardia by id."""
    guardia = await service.obtener_guardia(guardia_id)
    return GuardiaResponse.model_validate(guardia)


@router.patch("/{guardia_id}", response_model=GuardiaResponse)
async def actualizar_guardia(
    guardia_id: uuid.UUID,
    data: GuardiaUpdate,
    _: None = Depends(require_permission("guardias:registrar")),
    service: GuardiaService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a guardia's state or metadata.

    - COORDINADOR/ADMIN can update any guardia.
    - Other users can only update their own guardias.
    """
    is_coordinador = await _is_coordinador_global(db, current_user)

    # For non-coordinators, find the user's asignacion_id
    creador_asignacion_id = None
    if not is_coordinador:
        from app.repositories.asignacion_repository import AsignacionRepository

        asig_repo = AsignacionRepository(db, tenant_id=current_user.tenant_id)
        asignaciones = await asig_repo.get_many(
            filters={"usuario_id": current_user.id},
        )
        # We need a specific asignacion_id — first one matching the guardia's
        guardia = await service.obtener_guardia(guardia_id)
        for a in asignaciones:
            if a.id == guardia.asignacion_id:
                creador_asignacion_id = a.id
                break

    guardia = await service.actualizar_estado_guardia(
        guardia_id,
        data,
        actor_id=current_user.id,
        es_coordinador=is_coordinador,
        creador_asignacion_id=creador_asignacion_id,
    )
    return GuardiaResponse.model_validate(guardia)

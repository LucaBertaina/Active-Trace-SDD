"""API router for assignment management — CRUD with validity.

All endpoints are protected by ``require_permission("equipos:asignar")``,
which restricts access to COORDINADOR and ADMIN roles.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.asignacion import (
    AsignacionCreate,
    AsignacionResponse,
    AsignacionUpdate,
)
from app.schemas.auth import CurrentUser
from app.services.asignacion_service import AsignacionService

router = APIRouter(prefix="/admin/usuarios", tags=["asignaciones"])

# Secondary router for /asignaciones (standalone)
asignaciones_router = APIRouter(prefix="/asignaciones", tags=["asignaciones"])


def _get_service(db: AsyncSession = Depends(get_session),
                 current_user: CurrentUser = Depends(get_current_user)) -> AsignacionService:
    """Dependency factory for AsignacionService."""
    return AsignacionService(db, tenant_id=current_user.tenant_id)


# ── Nested under /admin/usuarios/{usuario_id}/asignaciones ─────────────


@router.post("/{usuario_id}/asignaciones", response_model=AsignacionResponse,
             status_code=status.HTTP_201_CREATED)
async def crear_asignacion(
    usuario_id: uuid.UUID,
    data: AsignacionCreate,
    _: None = Depends(require_permission("equipos:asignar")),
    service: AsignacionService = Depends(_get_service),
) -> AsignacionResponse:
    """Create an assignment for a user."""
    # Override usuario_id from path
    asignacion = await service.crear(
        usuario_id=usuario_id,
        rol_id=data.rol_id,
        desde=data.desde,
        materia_id=data.materia_id,
        carrera_id=data.carrera_id,
        cohorte_id=data.cohorte_id,
        comisiones=data.comisiones,
        responsable_id=data.responsable_id,
        hasta=data.hasta,
    )
    return AsignacionResponse.model_validate(asignacion)


@router.get("/{usuario_id}/asignaciones", response_model=list[AsignacionResponse])
async def listar_asignaciones_usuario(
    usuario_id: uuid.UUID,
    _: None = Depends(require_permission("equipos:asignar")),
    service: AsignacionService = Depends(_get_service),
) -> list[AsignacionResponse]:
    """List all assignments for a specific user."""
    asignaciones = await service.listar_por_usuario(usuario_id)
    return [AsignacionResponse.model_validate(a) for a in asignaciones]


# ── Standalone under /asignaciones ────────────────────────────────────


@asignaciones_router.get("/", response_model=list[AsignacionResponse])
async def listar_asignaciones(
    usuario_id: uuid.UUID | None = Query(None),
    materia_id: uuid.UUID | None = Query(None),
    carrera_id: uuid.UUID | None = Query(None),
    rol_id: uuid.UUID | None = Query(None),
    vigente: bool | None = Query(None, description="Filter by validity"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    _: None = Depends(require_permission("equipos:asignar")),
    service: AsignacionService = Depends(_get_service),
) -> list[AsignacionResponse]:
    """List all assignments with optional filters."""
    asignaciones = await service.listar(
        usuario_id=usuario_id,
        materia_id=materia_id,
        carrera_id=carrera_id,
        rol_id=rol_id,
        vigente=vigente,
        limit=limit,
        offset=offset,
    )
    return [AsignacionResponse.model_validate(a) for a in asignaciones]


@asignaciones_router.patch("/{asignacion_id}", response_model=AsignacionResponse)
async def actualizar_asignacion(
    asignacion_id: uuid.UUID,
    data: AsignacionUpdate,
    _: None = Depends(require_permission("equipos:asignar")),
    service: AsignacionService = Depends(_get_service),
) -> AsignacionResponse:
    """Update an assignment (partial)."""
    update_kwargs = data.model_dump(exclude_unset=True)
    asignacion = await service.actualizar(asignacion_id, **update_kwargs)
    if asignacion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Assignment not found")
    return AsignacionResponse.model_validate(asignacion)


@asignaciones_router.delete("/{asignacion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_asignacion(
    asignacion_id: uuid.UUID,
    _: None = Depends(require_permission("equipos:asignar")),
    service: AsignacionService = Depends(_get_service),
) -> None:
    """Soft-delete an assignment."""
    deleted = await service.eliminar(asignacion_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Assignment not found")
    return None

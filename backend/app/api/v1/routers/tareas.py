"""Router de tareas — endpoints para el módulo de tareas internas.

Todos los endpoints requieren autenticación JWT. Los endpoints de
creación/actualización/eliminación requieren permiso ``tareas:gestionar``.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.models.enums import EstadoTarea
from app.schemas.auth import CurrentUser
from app.schemas.tarea import (
    ComentarioCreateSchema,
    ComentarioTareaSchema,
    TareaCreateSchema,
    TareaDetalleSchema,
    TareaListSchema,
    TareaResponseSchema,
    TareaUpdateSchema,
)
from app.services.tarea_service import TareaService

router = APIRouter(prefix="/tareas", tags=["tareas"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> TareaService:
    """Dependency factory for TareaService."""
    return TareaService(db, tenant_id=current_user.tenant_id, usuario_actual=current_user.id)


# ══════════════════════════════════════════════════════════════════════════════
# GET /tareas — list tareas with filters
# ══════════════════════════════════════════════════════════════════════════════


@router.get("", response_model=list[TareaListSchema])
async def listar_tareas(
    scope: str = Query("propio", description="propio|global"),
    estado: EstadoTarea | None = None,
    materia_id: uuid.UUID | None = None,
    asignado_a: uuid.UUID | None = None,
    asignado_por: uuid.UUID | None = None,
    q: str | None = None,
    service: TareaService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[TareaListSchema]:
    """List tareas visible to the authenticated user.

    Scope logic:
    - PROFESOR/TUTOR → ``scope=propio`` (default) — automatically scoped to
      ``asignado_a=<current_user.id>``
    - COORDINADOR/ADMIN → ``scope=global`` — no automatic scope, filters apply on top
    """
    # Determine scope: if global, no automatic asignado_a filter
    if scope == "propio":
        tareas_data = await service.listar(
            asignado_a=current_user.id,
            estado=estado,
            materia_id=materia_id,
            asignado_por=asignado_por,
            q=q,
        )
    else:
        tareas_data = await service.listar(
            asignado_a=asignado_a,
            estado=estado,
            materia_id=materia_id,
            asignado_por=asignado_por,
            q=q,
        )

    return [TareaListSchema(**t) for t in tareas_data]


# ══════════════════════════════════════════════════════════════════════════════
# POST /tareas — create tarea
# ══════════════════════════════════════════════════════════════════════════════


@router.post("", response_model=TareaResponseSchema, status_code=status.HTTP_201_CREATED)
async def crear_tarea(
    request: TareaCreateSchema,
    _: None = Depends(require_permission("tareas:gestionar")),
    service: TareaService = Depends(_get_service),
) -> TareaResponseSchema:
    """Create a new tarea.

    Requires ``tareas:gestionar`` permission.
    """
    tarea = await service.crear(request)

    return TareaResponseSchema(
        id=tarea.id,
        tenant_id=tarea.tenant_id,
        materia_id=tarea.materia_id,
        asignado_a=tarea.asignado_a,
        asignado_por=tarea.asignado_por,
        estado=tarea.estado,
        descripcion=tarea.descripcion,
        contexto_id=tarea.contexto_id,
        created_at=tarea.created_at,
        updated_at=tarea.updated_at,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /tareas/{id} — get single tarea with comments
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/{id}", response_model=TareaDetalleSchema)
async def obtener_tarea(
    id: uuid.UUID,
    service: TareaService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> TareaDetalleSchema:
    """Get a single tarea by ID with its comments."""
    tarea_data = await service.obtener(id)
    if tarea_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada",
        )
    return TareaDetalleSchema(
        id=tarea_data["id"],
        tenant_id=tarea_data["tenant_id"],
        materia_id=tarea_data["materia_id"],
        asignado_a=tarea_data["asignado_a"],
        asignado_por=tarea_data["asignado_por"],
        estado=tarea_data["estado"],
        descripcion=tarea_data["descripcion"],
        contexto_id=tarea_data["contexto_id"],
        created_at=tarea_data["created_at"],
        updated_at=tarea_data["updated_at"],
        comentarios=[ComentarioTareaSchema(**c) for c in tarea_data["comentarios"]],
    )


# ══════════════════════════════════════════════════════════════════════════════
# PUT /tareas/{id} — update tarea (state and/or delegation)
# ══════════════════════════════════════════════════════════════════════════════


@router.put("/{id}", response_model=TareaResponseSchema)
async def actualizar_tarea(
    id: uuid.UUID,
    request: TareaUpdateSchema,
    _: None = Depends(require_permission("tareas:gestionar")),
    service: TareaService = Depends(_get_service),
) -> TareaResponseSchema:
    """Update a tarea's state and/or delegated user.

    Requires ``tareas:gestionar`` permission.
    Returns 422 for invalid state transitions.
    """
    try:
        tarea = await service.actualizar(id, request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if tarea is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada",
        )

    return TareaResponseSchema(
        id=tarea.id,
        tenant_id=tarea.tenant_id,
        materia_id=tarea.materia_id,
        asignado_a=tarea.asignado_a,
        asignado_por=tarea.asignado_por,
        estado=tarea.estado,
        descripcion=tarea.descripcion,
        contexto_id=tarea.contexto_id,
        created_at=tarea.created_at,
        updated_at=tarea.updated_at,
    )


# ══════════════════════════════════════════════════════════════════════════════
# DELETE /tareas/{id} — soft-delete tarea
# ══════════════════════════════════════════════════════════════════════════════


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_tarea(
    id: uuid.UUID,
    _: None = Depends(require_permission("tareas:gestionar")),
    service: TareaService = Depends(_get_service),
) -> None:
    """Soft-delete a tarea.

    Requires ``tareas:gestionar`` permission.
    Returns 204 with no content.
    """
    deleted = await service.eliminar(id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada",
        )


# ══════════════════════════════════════════════════════════════════════════════
# POST /tareas/{id}/comentarios — add comment
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/{id}/comentarios", response_model=ComentarioTareaSchema, status_code=status.HTTP_201_CREATED)
async def agregar_comentario(
    id: uuid.UUID,
    request: ComentarioCreateSchema,
    _: None = Depends(require_permission("tareas:gestionar")),
    service: TareaService = Depends(_get_service),
) -> ComentarioTareaSchema:
    """Add a comment to a tarea.

    Requires ``tareas:gestionar`` permission.
    """
    try:
        comentario = await service.agregar_comentario(id, request.texto)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return ComentarioTareaSchema(
        id=comentario.id,
        tarea_id=comentario.tarea_id,
        autor_id=comentario.autor_id,
        texto=comentario.texto,
        created_at=comentario.created_at,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /tareas/{id}/comentarios — list comments
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/{id}/comentarios", response_model=list[ComentarioTareaSchema])
async def listar_comentarios(
    id: uuid.UUID,
    _: None = Depends(require_permission("tareas:gestionar")),
    service: TareaService = Depends(_get_service),
) -> list[ComentarioTareaSchema]:
    """List all comments for a tarea.

    Requires ``tareas:gestionar`` permission.
    """
    tarea_data = await service.obtener(id)
    if tarea_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada",
        )
    return [ComentarioTareaSchema(**c) for c in tarea_data["comentarios"]]

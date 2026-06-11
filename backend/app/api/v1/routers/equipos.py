"""API router for team-level operations — mis-equipos, batch assign, clone, vigencia, export.

All endpoints require authentication. Read endpoints require ``equipos:ver``,
write endpoints require ``equipos:asignar``. Write operations register audit
events with code ``ASIGNACION_MODIFICAR``.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.auth import CurrentUser
from app.schemas.equipo import (
    EquipoClonarRequest,
    EquipoClonarResponse,
    EquipoCreate,
    EquipoMasivaResponse,
    EquipoResponse,
    EquipoVigenciaResponse,
    EquipoVigenciaUpdate,
)
from app.services.audit_service import audit, AUDIT_ASIGNACION_MODIFICAR
from app.services.equipo_service import EquipoService

router = APIRouter(prefix="/equipos", tags=["equipos"])


def _get_equipo_service(
    db: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> EquipoService:
    """Dependency factory for ``EquipoService``."""
    return EquipoService(db, tenant_id=current_user.tenant_id)


def _build_equipo_response(asignacion: object) -> dict:
    """Build an ``EquipoResponse`` dict from an ``Asignacion`` instance.

    Populates ``usuario_nombre`` and ``usuario_apellidos`` as empty strings
    by default — the service layer does not resolve user names for API
    responses (that is a frontend concern).
    """
    return EquipoResponse(
        id=asignacion.id,
        usuario_id=asignacion.usuario_id,
        rol_id=asignacion.rol_id,
        materia_id=asignacion.materia_id,
        carrera_id=asignacion.carrera_id,
        cohorte_id=asignacion.cohorte_id,
        comisiones=asignacion.comisiones,
        responsable_id=asignacion.responsable_id,
        desde=asignacion.desde,
        hasta=asignacion.hasta,
        estado_vigencia=getattr(asignacion, "estado_vigencia", None),
    )


# ── Read endpoints ─────────────────────────────────────────────────────────


@router.get("/mis-equipos", response_model=list[EquipoResponse])
async def mis_equipos(
    vigente: bool | None = Query(None),
    materia_id: uuid.UUID | None = Query(None),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    rol_id: uuid.UUID | None = Query(None),
    _: None = Depends(require_permission("equipos:ver")),
    service: EquipoService = Depends(_get_equipo_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[EquipoResponse]:
    """Return the current user's team assignments with optional filters.

    Filters: ``vigente``, ``materia_id``, ``carrera_id``, ``cohorte_id``,
    ``rol_id``.
    """
    asignaciones = await service.mis_equipos(
        usuario_id=current_user.id,
        vigente=vigente,
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        rol_id=rol_id,
    )
    return [_build_equipo_response(a) for a in asignaciones]


@router.get("/{materia_id}/{carrera_id}/{cohorte_id}", response_model=list[EquipoResponse])
async def obtener_equipo(
    materia_id: uuid.UUID,
    carrera_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    _: None = Depends(require_permission("equipos:ver")),
    service: EquipoService = Depends(_get_equipo_service),
) -> list[EquipoResponse]:
    """Return all assignments for a specific team tuple.

    Accessible to users with ``equipos:ver`` (PROFESOR, TUTOR, NEXO,
    COORDINADOR, ADMIN).
    """
    asignaciones = await service.obtener_equipo(materia_id, carrera_id, cohorte_id)
    return [_build_equipo_response(a) for a in asignaciones]


# ── Write endpoints ────────────────────────────────────────────────────────


@router.post(
    "/asignacion-masiva",
    response_model=EquipoMasivaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def asignacion_masiva(
    data: EquipoCreate,
    _: None = Depends(require_permission("equipos:asignar")),
    service: EquipoService = Depends(_get_equipo_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> EquipoMasivaResponse:
    """Batch assign multiple users to a team in one transaction.

    Validates all users exist in the tenant before inserting. If any user
    is invalid, returns **422** with the list of invalid IDs.
    """
    try:
        creadas = await service.asignacion_masiva(
            usuario_ids=data.usuario_ids,
            rol_id=data.rol_id,
            materia_id=data.materia_id,
            carrera_id=data.carrera_id,
            cohorte_id=data.cohorte_id,
            comisiones=data.comisiones,
            responsable_id=data.responsable_id,
            desde=data.desde,
            hasta=data.hasta,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(e),
        )

    await audit(
        accion=AUDIT_ASIGNACION_MODIFICAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        detalle={
            "operacion": "asignacion_masiva",
            "cantidad": len(creadas),
            "materia_id": str(data.materia_id),
            "carrera_id": str(data.carrera_id),
            "cohorte_id": str(data.cohorte_id),
        },
        filas_afectadas=len(creadas),
    )

    return EquipoMasivaResponse(
        creadas=len(creadas),
        asignaciones=[_build_equipo_response(a) for a in creadas],
    )


@router.post(
    "/clonar",
    response_model=EquipoClonarResponse,
    status_code=status.HTTP_201_CREATED,
)
async def clonar_equipo(
    data: EquipoClonarRequest,
    _: None = Depends(require_permission("equipos:asignar")),
    service: EquipoService = Depends(_get_equipo_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> EquipoClonarResponse:
    """Clone a team's vigentes assignments to a new academic context.

    Returns **409** if the destination already has assignments.
    Returns **422** if the origin has no vigentes assignments.
    """
    try:
        clonadas = await service.clonar_equipo(
            origen_materia_id=data.origen_materia_id,
            origen_carrera_id=data.origen_carrera_id,
            origen_cohorte_id=data.origen_cohorte_id,
            destino_materia_id=data.destino_materia_id,
            destino_carrera_id=data.destino_carrera_id,
            destino_cohorte_id=data.destino_cohorte_id,
            nuevo_desde=data.nuevo_desde,
            nuevo_hasta=data.nuevo_hasta,
        )
    except ValueError as e:
        detail = str(e)
        if "ya tiene asignaciones" in detail:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=detail,
            )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=detail,
        )

    await audit(
        accion=AUDIT_ASIGNACION_MODIFICAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        detalle={
            "operacion": "clonar_equipo",
            "cantidad": len(clonadas),
            "origen": {
                "materia_id": str(data.origen_materia_id),
                "carrera_id": str(data.origen_carrera_id),
                "cohorte_id": str(data.origen_cohorte_id),
            },
            "destino": {
                "materia_id": str(data.destino_materia_id),
                "carrera_id": str(data.destino_carrera_id),
                "cohorte_id": str(data.destino_cohorte_id),
            },
        },
        filas_afectadas=len(clonadas),
    )

    return EquipoClonarResponse(
        clonadas=len(clonadas),
        asignaciones=[_build_equipo_response(a) for a in clonadas],
    )


@router.patch(
    "/{materia_id}/{carrera_id}/{cohorte_id}/vigencia",
    response_model=EquipoVigenciaResponse,
)
async def actualizar_vigencia(
    materia_id: uuid.UUID,
    carrera_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    data: EquipoVigenciaUpdate,
    _: None = Depends(require_permission("equipos:asignar")),
    service: EquipoService = Depends(_get_equipo_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> EquipoVigenciaResponse:
    """Update validity dates for all assignments in a team.

    Only provided fields (``desde``, ``hasta``) are updated; omitted fields
    are preserved. Returns the number of affected assignments.
    """
    afectadas = await service.actualizar_vigencia_equipo(
        materia_id, carrera_id, cohorte_id,
        desde=data.desde,
        hasta=data.hasta,
    )

    await audit(
        accion=AUDIT_ASIGNACION_MODIFICAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        detalle={
            "operacion": "actualizar_vigencia",
            "materia_id": str(materia_id),
            "carrera_id": str(carrera_id),
            "cohorte_id": str(cohorte_id),
            "desde_valor": data.desde.isoformat() if data.desde else None,
            "hasta_valor": data.hasta.isoformat() if data.hasta else None,
        },
        filas_afectadas=afectadas,
    )

    return EquipoVigenciaResponse(afectadas=afectadas)


@router.get("/{materia_id}/{carrera_id}/{cohorte_id}/exportar")
async def exportar_equipo(
    materia_id: uuid.UUID,
    carrera_id: uuid.UUID,
    cohorte_id: uuid.UUID,
    _: None = Depends(require_permission("equipos:ver")),
    service: EquipoService = Depends(_get_equipo_service),
) -> StreamingResponse:
    """Export team data as a downloadable .xlsx file.

    The file contains one row per assignment with columns:
    Docente, Rol, Materia, Carrera, Cohorte, Comisiones, Desde, Hasta, Estado.
    """
    contenido = await service.exportar_equipo(materia_id, carrera_id, cohorte_id)
    filename = f"equipo_{materia_id}_{carrera_id}_{cohorte_id}.xlsx"
    return StreamingResponse(
        iter([contenido]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


__all__ = ["router"]

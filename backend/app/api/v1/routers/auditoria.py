"""Router de auditoría — endpoints agregados para el Panel de Interacciones.

Provee 4 endpoints de solo lectura bajo ``/api/v1/auditoria/*``, todos
protegidos con el permiso ``auditoria:ver``.

Sigue Clean Architecture: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.routers.audit_log import AuditLogResponse
from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.auditoria import (
    AccionesPorDiaItem,
    EstadoComunicacionItem,
    InteraccionItem,
    UltimasAccionesResponse,
)
from app.services.auditoria_service import AuditoriaService

auditoria_router = APIRouter(prefix="/auditoria", tags=["auditoria"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> AuditoriaService:
    """Factory dependency for ``AuditoriaService``."""
    return AuditoriaService(
        db=db,
        tenant_id=current_user.tenant_id,
        usuario_id=current_user.id,
        roles_usuario=current_user.roles,
    )


@auditoria_router.get(
    "/acciones-por-dia",
    response_model=list[AccionesPorDiaItem],
)
async def listar_acciones_por_dia(
    desde: str | None = Query(None, description="Start date (ISO 8601, inclusive)"),
    hasta: str | None = Query(None, description="End date (ISO 8601, inclusive)"),
    materia_id: uuid.UUID | None = Query(None, description="Filter by materia UUID"),
    actor_id: uuid.UUID | None = Query(None, description="Filter by actor UUID"),
    _: None = Depends(require_permission("auditoria:ver")),
    service: AuditoriaService = Depends(_get_service),
):
    """Retorna acciones del log de auditoría agrupadas por día.

    Scoped al tenant del usuario autenticado. Para COORDINADOR, solo
    materias donde tiene ``Asignacion``.
    """
    items = await service.get_acciones_por_dia(
        desde=desde,
        hasta=hasta,
        materia_id=materia_id,
        actor_id=actor_id,
    )
    return [AccionesPorDiaItem(**row) for row in items]


@auditoria_router.get(
    "/estado-comunicaciones",
    response_model=list[EstadoComunicacionItem],
)
async def listar_estado_comunicaciones(
    desde: str | None = Query(None, description="Start date (ISO 8601, inclusive)"),
    hasta: str | None = Query(None, description="End date (ISO 8601, inclusive)"),
    materia_id: uuid.UUID | None = Query(None, description="Filter by materia UUID"),
    enviado_por: uuid.UUID | None = Query(None, description="Filter by sender UUID"),
    _: None = Depends(require_permission("auditoria:ver")),
    service: AuditoriaService = Depends(_get_service),
):
    """Retorna distribución de estados de comunicaciones por docente y materia.

    Scoped al tenant del usuario autenticado. Para COORDINADOR, solo
    materias donde tiene ``Asignacion``.
    """
    items = await service.get_estado_comunicaciones(
        desde=desde,
        hasta=hasta,
        materia_id=materia_id,
        enviado_por=enviado_por,
    )
    return [EstadoComunicacionItem(**row) for row in items]


@auditoria_router.get(
    "/interacciones",
    response_model=list[InteraccionItem],
)
async def listar_interacciones(
    desde: str | None = Query(None, description="Start datetime (ISO 8601, inclusive)"),
    hasta: str | None = Query(None, description="End datetime (ISO 8601, inclusive)"),
    materia_id: uuid.UUID | None = Query(None, description="Filter by materia UUID"),
    actor_id: uuid.UUID | None = Query(None, description="Filter by actor UUID"),
    _: None = Depends(require_permission("auditoria:ver")),
    service: AuditoriaService = Depends(_get_service),
):
    """Retorna métricas de uso por docente×materia y tipo de acción.

    Scoped al tenant del usuario autenticado. Para COORDINADOR, solo
    materias donde tiene ``Asignacion``.
    """
    items = await service.get_interacciones(
        desde=desde,
        hasta=hasta,
        materia_id=materia_id,
        actor_id=actor_id,
    )
    return [InteraccionItem(**row) for row in items]


@auditoria_router.get(
    "/ultimas-acciones",
    response_model=UltimasAccionesResponse,
)
async def listar_ultimas_acciones(
    limit: int = Query(200, ge=1, description="Max entries (capped at 1000)"),
    desde: str | None = Query(None, description="Start datetime (ISO 8601, inclusive)"),
    hasta: str | None = Query(None, description="End datetime (ISO 8601, inclusive)"),
    materia_id: uuid.UUID | None = Query(None, description="Filter by materia UUID"),
    actor_id: uuid.UUID | None = Query(None, description="Filter by actor UUID"),
    _: None = Depends(require_permission("auditoria:ver")),
    service: AuditoriaService = Depends(_get_service),
):
    """Retorna las últimas N entradas del log de auditoría.

    Scoped al tenant del usuario autenticado. Para COORDINADOR, solo
    materias donde tiene ``Asignacion``.
    """
    effective_limit = min(limit, 1000)
    items = await service.get_ultimas_acciones(
        limit=effective_limit,
        desde=desde,
        hasta=hasta,
        materia_id=materia_id,
        actor_id=actor_id,
    )
    return UltimasAccionesResponse(
        items=[AuditLogResponse.model_validate(item) for item in items],
        total=len(items),
        limit=effective_limit,
    )

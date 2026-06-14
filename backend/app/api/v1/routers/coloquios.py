"""Router de coloquios — endpoints para evaluaciones, reservas, resultados,
fechas académicas, padrón de convocados y agenda consolidada.

Sigue el patrón: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.models.enums import EstadoReserva, TipoEvaluacion
from app.schemas.auth import CurrentUser
from app.schemas.coloquio import (
    AgendaItemResponse,
    ConvocadoResponse,
    EvaluacionCreate,
    EvaluacionListResponse,
    EvaluacionResponse,
    FechaAcademicaCreate,
    FechaAcademicaResponse,
    FechaAcademicaUpdate,
    MetricasResponse,
    PadronColoquioImport,
    ReservaCreate,
    ReservaResponse,
    ResultadoBatchCreate,
    ResultadoCreate,
    ResultadoResponse,
    TurnoResponse,
)
from app.services.evaluacion_service import EvaluacionService
from app.services.fecha_academica_service import FechaAcademicaService

router = APIRouter(tags=["coloquios"])


def _get_evaluacion_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> EvaluacionService:
    return EvaluacionService(db, tenant_id=current_user.tenant_id)


def _get_fecha_academica_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> FechaAcademicaService:
    return FechaAcademicaService(db, tenant_id=current_user.tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# Fechas Académicas (F5.4)
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/coloquios/fechas-academicas",
    response_model=FechaAcademicaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_fecha_academica(
    data: FechaAcademicaCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: FechaAcademicaService = Depends(_get_fecha_academica_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Create a new academic date."""
    entity = await service.crear(data, actor_id=current_user.id)
    return FechaAcademicaResponse.model_validate(entity)


@router.get(
    "/coloquios/fechas-academicas",
    response_model=list[FechaAcademicaResponse],
)
async def listar_fechas_academicas(
    materia_id: uuid.UUID | None = Query(default=None),
    cohorte_id: uuid.UUID | None = Query(default=None),
    tipo: TipoEvaluacion | None = Query(default=None),
    periodo: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: FechaAcademicaService = Depends(_get_fecha_academica_service),
):
    """List academic dates with optional filters."""
    fechas = await service.listar(
        materia_id=materia_id,
        cohorte_id=cohorte_id,
        tipo=tipo,
        periodo=periodo,
        limit=limit,
        offset=offset,
    )
    return [FechaAcademicaResponse.model_validate(f) for f in fechas]


@router.get(
    "/coloquios/fechas-academicas/{id}",
    response_model=FechaAcademicaResponse,
)
async def obtener_fecha_academica(
    id: uuid.UUID,
    service: FechaAcademicaService = Depends(_get_fecha_academica_service),
):
    """Get a single academic date by ID."""
    entity = await service.obtener(id)
    return FechaAcademicaResponse.model_validate(entity)


@router.patch(
    "/coloquios/fechas-academicas/{id}",
    response_model=FechaAcademicaResponse,
)
async def actualizar_fecha_academica(
    id: uuid.UUID,
    data: FechaAcademicaUpdate,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: FechaAcademicaService = Depends(_get_fecha_academica_service),
):
    """Update an academic date."""
    entity = await service.actualizar(id, data)
    return FechaAcademicaResponse.model_validate(entity)


@router.delete(
    "/coloquios/fechas-academicas/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_fecha_academica(
    id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: FechaAcademicaService = Depends(_get_fecha_academica_service),
):
    """Soft-delete an academic date."""
    await service.eliminar(id)


# ══════════════════════════════════════════════════════════════════════════════
# Métricas (F7.1)
# ══════════════════════════════════════════════════════════════════════════════


@router.get(
    "/coloquios/metricas",
    response_model=MetricasResponse,
)
async def obtener_metricas(
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Get consolidated metrics for the evaluacion module."""
    metrics = await service.obtener_metricas()
    return MetricasResponse(**metrics)


# ══════════════════════════════════════════════════════════════════════════════
# Convocatorias (F7.3, F7.4)
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/coloquios",
    response_model=EvaluacionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_convocatoria(
    data: EvaluacionCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Create an evaluation call (convocatoria) with turnos."""
    evaluacion = await service.crear_convocatoria(data, actor_id=current_user.id)

    # Load turnos
    from app.services.evaluacion_service import EvaluacionService as ES

    full = await service.obtener_convocatoria(evaluacion.id)
    return EvaluacionResponse.model_validate(full)


@router.get(
    "/coloquios",
    response_model=list[EvaluacionListResponse],
)
async def listar_convocatorias(
    materia_id: uuid.UUID | None = Query(default=None),
    cohorte_id: uuid.UUID | None = Query(default=None),
    tipo: TipoEvaluacion | None = Query(default=None),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """List evaluation calls with operational metrics."""
    results = await service.listar_convocatorias(
        materia_id=materia_id,
        cohorte_id=cohorte_id,
        tipo=tipo,
    )
    return [EvaluacionListResponse(**r) for r in results]


@router.get(
    "/coloquios/{id}",
    response_model=EvaluacionResponse,
)
async def obtener_convocatoria(
    id: uuid.UUID,
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Get a single evaluation call with its turnos."""
    evaluacion = await service.obtener_convocatoria(id)
    # Manually construct response since we use a non-ORM dict approach
    result = {
        "id": evaluacion.id,
        "materia_id": evaluacion.materia_id,
        "cohorte_id": evaluacion.cohorte_id,
        "tipo": evaluacion.tipo,
        "instancia": evaluacion.instancia,
        "dias_disponibles": evaluacion.dias_disponibles,
        "created_at": evaluacion.created_at,
        "deleted_at": evaluacion.deleted_at,
        "turnos": [TurnoResponse(**t) for t in getattr(evaluacion, "turnos", [])],
    }
    return EvaluacionResponse(**result)


# ══════════════════════════════════════════════════════════════════════════════
# Padrón de alumnos (F7.2)
# ══════════════════════════════════════════════════════════════════════════════


@router.post(
    "/coloquios/{id}/convocados",
    status_code=status.HTTP_201_CREATED,
)
async def importar_convocados(
    id: uuid.UUID,
    data: PadronColoquioImport,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Import students into an evaluation call's padron."""
    count = await service.importar_convocados(id, data.alumno_ids)
    return {"importados": count}


@router.get(
    "/coloquios/{id}/convocados",
    response_model=list[ConvocadoResponse],
)
async def listar_convocados(
    id: uuid.UUID,
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """List convened students for an evaluation call."""
    convocados = await service.listar_convocados(id)
    return [ConvocadoResponse(**c) for c in convocados]


@router.delete(
    "/coloquios/{id}/convocados/{alumno_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_convocado(
    id: uuid.UUID,
    alumno_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Remove a convened student from an evaluation call."""
    await service.eliminar_convocado(id, alumno_id)


# ══════════════════════════════════════════════════════════════════════════════
# Reservas de ALUMNO (FL-07)
# ══════════════════════════════════════════════════════════════════════════════


@router.get(
    "/coloquios/disponibles",
    response_model=list[dict],
)
async def listar_disponibles_para_alumno(
    _: None = Depends(require_permission("evaluaciones:reservar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """List available evaluation calls for the authenticated student."""
    disponibles = await service.listar_disponibles_para_alumno(current_user.id)
    return disponibles


@router.post(
    "/coloquios/{id}/turnos/{turno_id}/reservar",
    response_model=ReservaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def reservar_turno(
    id: uuid.UUID,
    turno_id: uuid.UUID,
    _: None = Depends(require_permission("evaluaciones:reservar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Reserve a turno in an evaluation call."""
    reserva = await service.reservar_turno(
        evaluacion_id=id,
        turno_id=turno_id,
        alumno_id=current_user.id,
        actor_id=current_user.id,
    )
    return ReservaResponse.model_validate(reserva)


@router.delete(
    "/coloquios/reservas/{reserva_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def cancelar_reserva(
    reserva_id: uuid.UUID,
    _: None = Depends(require_permission("evaluaciones:reservar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Cancel a reservation (own reservations only)."""
    await service.cancelar_reserva(
        reserva_id=reserva_id,
        alumno_id=current_user.id,
        actor_id=current_user.id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Resultados (F7.5)
# ══════════════════════════════════════════════════════════════════════════════


@router.get(
    "/coloquios/{id}/resultados",
    response_model=list[ResultadoResponse],
)
async def obtener_resultados(
    id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Get results for an evaluation call."""
    resultados = await service.obtener_resultados(id)
    return [ResultadoResponse(**r) for r in resultados]


@router.post(
    "/coloquios/{id}/resultados",
    status_code=status.HTTP_201_CREATED,
)
async def registrar_resultados(
    id: uuid.UUID,
    data: ResultadoBatchCreate,
    _: None = Depends(require_permission("calificaciones:importar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Register results in batch for an evaluation call."""
    items = [{"alumno_id": r.alumno_id, "nota_final": r.nota_final} for r in data.items]
    count = await service.registrar_resultados(
        evaluacion_id=id,
        items=items,
        actor_id=current_user.id,
    )
    return {"registrados": count}


# ══════════════════════════════════════════════════════════════════════════════
# Agenda
# ══════════════════════════════════════════════════════════════════════════════


@router.get(
    "/coloquios/agenda",
    response_model=list[AgendaItemResponse],
)
async def obtener_agenda(
    materia_id: uuid.UUID | None = Query(default=None),
    fecha_desde: str | None = Query(default=None),
    fecha_hasta: str | None = Query(default=None),
    estado: EstadoReserva | None = Query(default=None),
    _: None = Depends(require_permission("estructura:gestionar")),
    service: EvaluacionService = Depends(_get_evaluacion_service),
):
    """Get consolidated agenda of all reservations."""
    items = await service.obtener_agenda(
        materia_id=materia_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        estado=estado,
    )
    return [AgendaItemResponse(**i) for i in items]

"""API router for academic analysis, atrasados, ranking, monitors, and reports.

All endpoints require ``atrasados:ver`` permission. Read-only endpoints
register an ``ANALISIS_CONSULTAR`` audit event with filter details and
result count.

See ``openspec/changes/c-11-analisis-atrasados-reportes/`` for full specs.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.analisis import (
    AnalisisQueryParams,
    FiltrosMonitor,
    MonitorResponse,
)
from app.schemas.auth import CurrentUser
from app.services.analisis_service import AnalisisService
from app.services.audit_service import AUDIT_ANALISIS_CONSULTAR, audit

router = APIRouter(prefix="/analisis", tags=["analisis"])


def _get_analisis_service(
    db: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> AnalisisService:
    """Dependency factory for ``AnalisisService``."""
    return AnalisisService(
        session=db,
        tenant_id=current_user.tenant_id,
        current_user_id=current_user.id,
    )


# ── Atrasados (F2.2) ──────────────────────────────────────────────────────


@router.get("/atrasados")
async def listar_atrasados(
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    comision: str | None = Query(None),
    search: str | None = Query(None),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> list[dict]:
    """List students that are atrasados for a given subject.

    A student is atrasado if they have missing activities (no Calificacion
    record) or grades below the configured umbral threshold.
    """
    result = await service.listar_atrasados(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        comision=comision,
        search=search,
    )

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "atrasados",
            "filtros": {
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id) if carrera_id else None,
                "cohorte_id": str(cohorte_id) if cohorte_id else None,
                "comision": comision,
                "search": search,
            },
        },
        filas_afectadas=len(result),
    )

    return result


# ── Ranking (F2.3) ────────────────────────────────────────────────────────


@router.get("/ranking")
async def ranking_aprobadas(
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> list[dict]:
    """Rank students by number of approved activities (RN-09).

    Only students with at least one approved activity are included.
    """
    result = await service.ranking_aprobadas(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
    )

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "ranking",
            "filtros": {
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id) if carrera_id else None,
                "cohorte_id": str(cohorte_id) if cohorte_id else None,
            },
        },
        filas_afectadas=len(result),
    )

    return result


# ── Reportes rápidos (F2.4) ──────────────────────────────────────────────


@router.get("/reportes")
async def reportes_rapidos(
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Get consolidated academic metrics for a subject.

    Returns total_alumnos, actividades_detectadas, tasa_aprobacion,
    atrasados_count, and optional mensaje_info.
    """
    result = await service.reportes_rapidos(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
    )

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "reportes-rapidos",
            "filtros": {
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id) if carrera_id else None,
                "cohorte_id": str(cohorte_id) if cohorte_id else None,
            },
        },
        filas_afectadas=result.get("total_alumnos", 0),
    )

    return result


# ── Notas finales (F2.5) ─────────────────────────────────────────────────


@router.get("/notas-finales")
async def notas_finales(
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> list[dict]:
    """Aggregate final grades per student for a subject.

    Numeric grades are averaged; textual grades are converted to
    100% (approved) or 0% (not approved).
    """
    result = await service.notas_finales(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
    )

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "notas-finales",
            "filtros": {
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id) if carrera_id else None,
                "cohorte_id": str(cohorte_id) if cohorte_id else None,
            },
        },
        filas_afectadas=len(result),
    )

    return result


# ── Exportar TPs sin corregir (F2.6) ─────────────────────────────────────


@router.get("/exportar-sin-corregir")
async def exportar_sin_corregir(
    materia_id: uuid.UUID = Query(...),
    carrera_id: uuid.UUID | None = Query(None),
    cohorte_id: uuid.UUID | None = Query(None),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    """Export uncorrected TP assignments as .xlsx.

    Cross-references the finalización report with existing Calificacion
    records to identify textual activities that are finished but not graded.
    """
    contenido = await service.exportar_sin_corregir(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
    )

    filename = f"tps_sin_corregir_{materia_id}.xlsx"

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "exportar-sin-corregir",
            "filtros": {
                "materia_id": str(materia_id),
                "carrera_id": str(carrera_id) if carrera_id else None,
                "cohorte_id": str(cohorte_id) if cohorte_id else None,
            },
        },
        filas_afectadas=0,
    )

    return StreamingResponse(
        iter([contenido]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Monitor general (F2.7) ────────────────────────────────────────────────


@router.get("/monitor-general", response_model=MonitorResponse)
async def monitor_general(
    materia_id: uuid.UUID | None = Query(None),
    regional: str | None = Query(None),
    comision: str | None = Query(None),
    search: str | None = Query(None),
    estado: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> MonitorResponse:
    """Monitor all students in the tenant (general view).

    Filters: materia_id, regional, comision, search, estado.
    Paginated with default limit=50, max=200.
    """
    filtros = FiltrosMonitor(
        materia_id=materia_id,
        regional=regional,
        comision=comision,
        search=search,
        estado=estado,
        limit=limit,
        offset=offset,
    )

    result = await service.monitorear(scope="general", filtros=filtros)

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "monitor-general",
            "filtros": {
                "materia_id": str(materia_id) if materia_id else None,
                "regional": regional,
                "comision": comision,
                "search": search,
                "estado": estado,
                "limit": limit,
                "offset": offset,
            },
        },
        filas_afectadas=result["total"],
    )

    return MonitorResponse(**result)


# ── Monitor seguimiento (F2.8, F2.9) ──────────────────────────────────────


@router.get("/monitor-seguimiento", response_model=MonitorResponse)
async def monitor_seguimiento(
    materia_id: uuid.UUID | None = Query(None),
    comision: str | None = Query(None),
    search: str | None = Query(None),
    estado: str | None = Query(None),
    minimo_aprobadas: int | None = Query(None),
    fecha_desde: str | None = Query(None),
    fecha_hasta: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _: None = Depends(require_permission("atrasados:ver")),
    service: AnalisisService = Depends(_get_analisis_service),
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
) -> MonitorResponse:
    """Monitor students assigned to the current user (tracking view).

    For TUTOR/PROFESOR: no regional filter (F2.8).
    For COORDINADOR/ADMIN: adds date range filter (F2.9).
    Paginated with default limit=50, max=200.
    """
    import json
    from datetime import datetime

    from dateutil import parser as date_parser

    fecha_desde_dt = None
    if fecha_desde:
        try:
            fecha_desde_dt = date_parser.parse(fecha_desde)
        except (ValueError, TypeError):
            pass

    fecha_hasta_dt = None
    if fecha_hasta:
        try:
            fecha_hasta_dt = date_parser.parse(fecha_hasta)
        except (ValueError, TypeError):
            pass

    filtros = FiltrosMonitor(
        materia_id=materia_id,
        comision=comision,
        search=search,
        estado=estado,
        minimo_aprobadas=minimo_aprobadas,
        fecha_desde=fecha_desde_dt,
        fecha_hasta=fecha_hasta_dt,
        limit=limit,
        offset=offset,
    )

    result = await service.monitorear(scope="seguimiento", filtros=filtros)

    await audit(
        accion=AUDIT_ANALISIS_CONSULTAR,
        db=db,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        materia_id=materia_id,
        detalle={
            "endpoint": "monitor-seguimiento",
            "filtros": {
                "materia_id": str(materia_id) if materia_id else None,
                "comision": comision,
                "search": search,
                "estado": estado,
                "minimo_aprobadas": minimo_aprobadas,
                "fecha_desde": fecha_desde,
                "fecha_hasta": fecha_hasta,
                "limit": limit,
                "offset": offset,
            },
        },
        filas_afectadas=result["total"],
    )

    return MonitorResponse(**result)


__all__ = ["router"]

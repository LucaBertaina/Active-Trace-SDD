"""Estructura académica router — CRUD endpoints for Carrera, Cohorte, Materia.

All endpoints require ``estructura:gestionar`` permission (ADMIN role).
DELETE sets ``estado = INACTIVA`` (logical deactivation), not physical delete.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_permission
from app.core.tenancy import get_tenant
from app.schemas.estructura_academica import (
    CarreraCreate,
    CarreraResponse,
    CarreraUpdate,
    CohorteCreate,
    CohorteResponse,
    CohorteUpdate,
    MateriaCreate,
    MateriaResponse,
    MateriaUpdate,
)
from app.services.carrera_service import CarreraService
from app.services.cohorte_service import CohorteService
from app.services.materia_service import MateriaService

router = APIRouter(
    prefix="/admin",
    tags=["estructura-academica"],
)


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _get_tenant_id() -> uuid.UUID:
    """Extract tenant_id from the current tenant context."""
    tenant = get_tenant()
    if tenant.tenant_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active tenant context",
        )
    return tenant.tenant_id


# ══════════════════════════════════════════════════════════════════════════════
# Carreras
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/carreras", response_model=list[CarreraResponse])
async def listar_carreras(
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """List all carreras for the active tenant."""
    tenant_id = _get_tenant_id()
    service = CarreraService(db, tenant_id=tenant_id)
    carreras = await service.listar()
    return [CarreraResponse.model_validate(c) for c in carreras]


@router.post("/carreras", response_model=CarreraResponse, status_code=status.HTTP_201_CREATED)
async def crear_carrera(
    data: CarreraCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new carrera."""
    tenant_id = _get_tenant_id()
    service = CarreraService(db, tenant_id=tenant_id)
    try:
        carrera = await service.crear(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CarreraResponse.model_validate(carrera)


@router.get("/carreras/{carrera_id}", response_model=CarreraResponse)
async def obtener_carrera(
    carrera_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single carrera by id."""
    tenant_id = _get_tenant_id()
    service = CarreraService(db, tenant_id=tenant_id)
    carrera = await service.obtener(carrera_id)
    return CarreraResponse.model_validate(carrera)


@router.patch("/carreras/{carrera_id}", response_model=CarreraResponse)
async def actualizar_carrera(
    carrera_id: uuid.UUID,
    data: CarreraUpdate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Update a carrera (partial update)."""
    tenant_id = _get_tenant_id()
    service = CarreraService(db, tenant_id=tenant_id)
    try:
        carrera = await service.actualizar(carrera_id, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CarreraResponse.model_validate(carrera)


@router.delete("/carreras/{carrera_id}", response_model=CarreraResponse)
async def desactivar_carrera(
    carrera_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a carrera (set estado = INACTIVA).

    Raises 409 Conflict if the carrera has active cohorts.
    """
    tenant_id = _get_tenant_id()
    service = CarreraService(db, tenant_id=tenant_id)
    try:
        carrera = await service.desactivar(carrera_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CarreraResponse.model_validate(carrera)


# ══════════════════════════════════════════════════════════════════════════════
# Cohortes
# ══════════════════════════════════════════════════════════════════════════════


def _to_cohorte_response(cohorte: Cohorte) -> CohorteResponse:
    """Convert a Cohorte ORM model to CohorteResponse, populating carrera_nombre."""
    resp = CohorteResponse.model_validate(cohorte)
    if cohorte.carrera:
        resp.carrera_nombre = cohorte.carrera.nombre
    return resp


@router.get("/cohortes", response_model=list[CohorteResponse])
async def listar_cohortes(
    carrera_id: uuid.UUID | None = Query(default=None, description="Filter by carrera"),
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """List all cohortes, optionally filtered by carrera_id."""
    tenant_id = _get_tenant_id()
    service = CohorteService(db, tenant_id=tenant_id)
    cohortes = await service.listar(carrera_id=carrera_id)
    return [_to_cohorte_response(c) for c in cohortes]


@router.post("/cohortes", response_model=CohorteResponse, status_code=status.HTTP_201_CREATED)
async def crear_cohorte(
    data: CohorteCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new cohorte."""
    tenant_id = _get_tenant_id()
    service = CohorteService(db, tenant_id=tenant_id)
    try:
        cohorte = await service.crear(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return _to_cohorte_response(cohorte)


@router.get("/cohortes/{cohorte_id}", response_model=CohorteResponse)
async def obtener_cohorte(
    cohorte_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single cohorte by id."""
    tenant_id = _get_tenant_id()
    service = CohorteService(db, tenant_id=tenant_id)
    cohorte = await service.obtener(cohorte_id)
    return _to_cohorte_response(cohorte)


@router.patch("/cohortes/{cohorte_id}", response_model=CohorteResponse)
async def actualizar_cohorte(
    cohorte_id: uuid.UUID,
    data: CohorteUpdate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Update a cohorte (partial update)."""
    tenant_id = _get_tenant_id()
    service = CohorteService(db, tenant_id=tenant_id)
    try:
        cohorte = await service.actualizar(cohorte_id, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return _to_cohorte_response(cohorte)


@router.delete("/cohortes/{cohorte_id}", response_model=CohorteResponse)
async def desactivar_cohorte(
    cohorte_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a cohorte (set estado = INACTIVA)."""
    tenant_id = _get_tenant_id()
    service = CohorteService(db, tenant_id=tenant_id)
    cohorte = await service.desactivar(cohorte_id)
    return _to_cohorte_response(cohorte)


# ══════════════════════════════════════════════════════════════════════════════
# Materias
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/materias", response_model=list[MateriaResponse])
async def listar_materias(
    estado: str | None = Query(default=None, description="Filter by estado (ACTIVA/INACTIVA)"),
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """List all materias, optionally filtered by estado."""
    tenant_id = _get_tenant_id()
    service = MateriaService(db, tenant_id=tenant_id)
    materias = await service.listar(estado=estado)
    return [MateriaResponse.model_validate(m) for m in materias]


@router.post("/materias", response_model=MateriaResponse, status_code=status.HTTP_201_CREATED)
async def crear_materia(
    data: MateriaCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Create a new materia."""
    tenant_id = _get_tenant_id()
    service = MateriaService(db, tenant_id=tenant_id)
    try:
        materia = await service.crear(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return MateriaResponse.model_validate(materia)


@router.get("/materias/{materia_id}", response_model=MateriaResponse)
async def obtener_materia(
    materia_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Get a single materia by id."""
    tenant_id = _get_tenant_id()
    service = MateriaService(db, tenant_id=tenant_id)
    materia = await service.obtener(materia_id)
    return MateriaResponse.model_validate(materia)


@router.patch("/materias/{materia_id}", response_model=MateriaResponse)
async def actualizar_materia(
    materia_id: uuid.UUID,
    data: MateriaUpdate,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Update a materia (partial update)."""
    tenant_id = _get_tenant_id()
    service = MateriaService(db, tenant_id=tenant_id)
    try:
        materia = await service.actualizar(materia_id, data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return MateriaResponse.model_validate(materia)


@router.delete("/materias/{materia_id}", response_model=MateriaResponse)
async def desactivar_materia(
    materia_id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a materia (set estado = INACTIVA)."""
    tenant_id = _get_tenant_id()
    service = MateriaService(db, tenant_id=tenant_id)
    materia = await service.desactivar(materia_id)
    return MateriaResponse.model_validate(materia)

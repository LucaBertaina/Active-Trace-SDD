"""Router de Salarios — salary grid CRUD (base + plus).

Endpoints under ``/api/v1/salarios/*``, protected with
``liquidaciones:ver`` (read) and ``liquidaciones:configurar-salarios`` (write).

Sigue Clean Architecture: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.salario_base import (
    SalarioBaseCreate,
    SalarioBaseResponse,
    SalarioBaseUpdate,
)
from app.schemas.salario_plus import (
    SalarioPlusCreate,
    SalarioPlusResponse,
    SalarioPlusUpdate,
)
from app.services.salario_service import SalarioService

salarios_router = APIRouter(prefix="/salarios", tags=["Salarios"])


def _get_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> SalarioService:
    """Factory dependency for ``SalarioService``."""
    return SalarioService(
        db=db,
        tenant_id=current_user.tenant_id,
        actor_id=current_user.id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# SalarioBase endpoints
# ══════════════════════════════════════════════════════════════════════════════


@salarios_router.get(
    "/base",
    response_model=list[SalarioBaseResponse],
)
async def listar_salarios_base(
    _: None = Depends(require_permission("liquidaciones:ver")),
    service: SalarioService = Depends(_get_service),
):
    """Return all base salary records for the tenant."""
    items = await service.listar_base()
    return [SalarioBaseResponse.model_validate(item) for item in items]


@salarios_router.post(
    "/base",
    response_model=SalarioBaseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_salario_base(
    body: SalarioBaseCreate,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Create a new base salary record."""
    result = await service.crear_base(body)
    return SalarioBaseResponse.model_validate(result)


@salarios_router.put(
    "/base/{base_id}",
    response_model=SalarioBaseResponse,
)
async def actualizar_salario_base(
    base_id: uuid.UUID,
    body: SalarioBaseUpdate,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Update an existing base salary record."""
    try:
        result = await service.actualizar_base(base_id, body)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return SalarioBaseResponse.model_validate(result)


@salarios_router.delete(
    "/base/{base_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_salario_base(
    base_id: uuid.UUID,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Soft-delete a base salary record."""
    try:
        await service.eliminar_base(base_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# ══════════════════════════════════════════════════════════════════════════════
# SalarioPlus endpoints
# ══════════════════════════════════════════════════════════════════════════════


@salarios_router.get(
    "/plus",
    response_model=list[SalarioPlusResponse],
)
async def listar_salarios_plus(
    _: None = Depends(require_permission("liquidaciones:ver")),
    service: SalarioService = Depends(_get_service),
):
    """Return all plus salary records for the tenant."""
    items = await service.listar_plus()
    return [SalarioPlusResponse.model_validate(item) for item in items]


@salarios_router.post(
    "/plus",
    response_model=SalarioPlusResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_salario_plus(
    body: SalarioPlusCreate,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Create a new plus salary record."""
    result = await service.crear_plus(body)
    return SalarioPlusResponse.model_validate(result)


@salarios_router.put(
    "/plus/{plus_id}",
    response_model=SalarioPlusResponse,
)
async def actualizar_salario_plus(
    plus_id: uuid.UUID,
    body: SalarioPlusUpdate,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Update an existing plus salary record."""
    try:
        result = await service.actualizar_plus(plus_id, body)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return SalarioPlusResponse.model_validate(result)


@salarios_router.delete(
    "/plus/{plus_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_salario_plus(
    plus_id: uuid.UUID,
    _: None = Depends(require_permission("liquidaciones:configurar-salarios")),
    service: SalarioService = Depends(_get_service),
):
    """Soft-delete a plus salary record."""
    try:
        await service.eliminar_plus(plus_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

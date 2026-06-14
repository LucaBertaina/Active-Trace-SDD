"""Router de programas — endpoints para gestión de programas de materia.

Sigue el patrón: Router → Service → Repository → Model.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.schemas.auth import CurrentUser
from app.schemas.programa_materia import (
    ProgramaMateriaCreate,
    ProgramaMateriaResponse,
)
from app.services.programa_materia_service import ProgramaMateriaService

programas_router = APIRouter(tags=["programas"])


def _get_programa_materia_service(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
) -> ProgramaMateriaService:
    return ProgramaMateriaService(db, tenant_id=current_user.tenant_id)


# ══════════════════════════════════════════════════════════════════════════════
# Create
# ══════════════════════════════════════════════════════════════════════════════


@programas_router.post(
    "/programas",
    response_model=ProgramaMateriaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def crear_programa(
    data: ProgramaMateriaCreate,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: ProgramaMateriaService = Depends(_get_programa_materia_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Create a new program document."""
    entity = await service.crear(data, actor_id=current_user.id)
    return ProgramaMateriaResponse.model_validate(entity)


# ══════════════════════════════════════════════════════════════════════════════
# Read
# ══════════════════════════════════════════════════════════════════════════════


@programas_router.get(
    "/programas",
    response_model=list[ProgramaMateriaResponse],
)
async def listar_programas(
    materia_id: uuid.UUID | None = Query(default=None),
    carrera_id: uuid.UUID | None = Query(default=None),
    cohorte_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: ProgramaMateriaService = Depends(_get_programa_materia_service),
):
    """List program documents with optional filters."""
    programas = await service.listar(
        materia_id=materia_id,
        carrera_id=carrera_id,
        cohorte_id=cohorte_id,
        limit=limit,
        offset=offset,
    )
    return [ProgramaMateriaResponse.model_validate(p) for p in programas]


@programas_router.get(
    "/programas/{id}",
    response_model=ProgramaMateriaResponse,
)
async def obtener_programa(
    id: uuid.UUID,
    service: ProgramaMateriaService = Depends(_get_programa_materia_service),
):
    """Get a single program document by ID."""
    entity = await service.obtener(id)
    return ProgramaMateriaResponse.model_validate(entity)


# ══════════════════════════════════════════════════════════════════════════════
# Delete
# ══════════════════════════════════════════════════════════════════════════════


@programas_router.delete(
    "/programas/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_programa(
    id: uuid.UUID,
    _: None = Depends(require_permission("estructura:gestionar")),
    service: ProgramaMateriaService = Depends(_get_programa_materia_service),
):
    """Soft-delete a program document."""
    await service.eliminar(id)

"""RBAC catalog router — read-only endpoints for roles and permissions.

All endpoints require authentication but NO specific permission (the catalog
is public to any authenticated user).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.repositories.permiso_repository import PermisoRepository
from app.repositories.rol_permiso_repository import RolPermisoRepository
from app.repositories.rol_repository import RolRepository
from app.schemas.auth import CurrentUser
from app.schemas.rbac import (
    PermisoEnRolResponse,
    PermisoResponse,
    RolConPermisosResponse,
    RolResponse,
)

router = APIRouter(tags=["rbac"])


# ══════════════════════════════════════════════════════════════════════════════
# GET /roles
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/roles", response_model=list[RolResponse])
async def list_roles(
    _current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return all active roles in the catalog.

    Requires authentication. No specific permission needed.
    """
    repo = RolRepository(db)
    roles = await repo.get_all()
    return [RolResponse.model_validate(r) for r in roles]


# ══════════════════════════════════════════════════════════════════════════════
# GET /roles/{id}
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/roles/{rol_id}", response_model=RolConPermisosResponse)
async def get_role(
    rol_id: uuid.UUID,
    _current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return a single role with its associated permissions.

    Requires authentication. 404 if the role does not exist.
    """
    rol_repo = RolRepository(db)
    rol = await rol_repo.get_by_id(rol_id)
    if rol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )

    # Fetch associated permissions via RolPermiso
    rp_repo = RolPermisoRepository(db)
    assignments = await rp_repo.get_by_rol_id(rol_id)

    # Build the list of PermisoEnRolResponse
    permisos_list: list[PermisoEnRolResponse] = []
    for rp in assignments:
        from app.models.permiso import Permiso
        from app.repositories.permiso_repository import PermisoRepository

        p_repo = PermisoRepository(db)
        permiso = await p_repo.get_by_id(rp.permiso_id)
        if permiso is not None:
            permisos_list.append(
                PermisoEnRolResponse(
                    id=permiso.id,
                    codigo=permiso.codigo,
                    modulo=permiso.modulo,
                    accion=permiso.accion,
                    descripcion=permiso.descripcion,
                    alcance=rp.alcance,
                )
            )

    return RolConPermisosResponse(
        id=rol.id,
        nombre=rol.nombre,
        descripcion=rol.descripcion,
        is_active=rol.is_active,
        permisos=permisos_list,
    )


# ══════════════════════════════════════════════════════════════════════════════
# GET /permisos
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/permisos", response_model=list[PermisoResponse])
async def list_permisos(
    modulo: str | None = Query(default=None, description="Filter by module"),
    _current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return all active permissions, optionally filtered by module.

    Requires authentication. No specific permission needed.
    """
    repo = PermisoRepository(db)
    permisos = await repo.get_all(modulo=modulo)
    return [PermisoResponse.model_validate(p) for p in permisos]


# ══════════════════════════════════════════════════════════════════════════════
# GET /roles/{id}/permisos
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/roles/{rol_id}/permisos", response_model=list[PermisoEnRolResponse])
async def get_role_permisos(
    rol_id: uuid.UUID,
    _current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return permissions for a specific role, including alcance.

    Requires authentication. Returns an empty list if the role has no
    permissions or does not exist.
    """
    rp_repo = RolPermisoRepository(db)
    assignments = await rp_repo.get_by_rol_id(rol_id)

    permisos_list: list[PermisoEnRolResponse] = []
    for rp in assignments:
        p_repo = PermisoRepository(db)
        permiso = await p_repo.get_by_id(rp.permiso_id)
        if permiso is not None:
            permisos_list.append(
                PermisoEnRolResponse(
                    id=permiso.id,
                    codigo=permiso.codigo,
                    modulo=permiso.modulo,
                    accion=permiso.accion,
                    descripcion=permiso.descripcion,
                    alcance=rp.alcance,
                )
            )

    return permisos_list

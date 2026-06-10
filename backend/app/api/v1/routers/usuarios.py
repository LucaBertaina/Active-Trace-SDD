"""API router for user management — CRUD with PII.

All endpoints are protected by ``require_permission("usuarios:gestionar")``,
which restricts access to ADMIN role only.

PII fields (DNI, CUIL, CBU, alias CBU) are encrypted at rest and decrypted
on read for authorized users only.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.auth import CurrentUser
from app.schemas.usuarios import (
    UsuarioCreate,
    UsuarioEstadoUpdate,
    UsuarioListResponse,
    UsuarioResponse,
    UsuarioUpdate,
)
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/admin/usuarios", tags=["usuarios"])


def _get_service(db: AsyncSession = Depends(get_session),
                 current_user: CurrentUser = Depends(get_current_user)) -> UsuarioService:
    """Dependency factory for UsuarioService."""
    return UsuarioService(db, tenant_id=current_user.tenant_id)


@router.get("/", response_model=list[UsuarioListResponse])
async def listar_usuarios(
    estado: str | None = Query(None, description="Filter by estado (ACTIVO/INACTIVO)"),
    regional: str | None = Query(None, description="Filter by regional"),
    search: str | None = Query(None, description="Search across name, surname, email"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    _: None = Depends(require_permission("usuarios:gestionar")),
    service: UsuarioService = Depends(_get_service),
) -> list[UsuarioListResponse]:
    """List users with optional filters.

    Returns a summary without sensitive PII fields.
    """
    users = await service.listar(
        estado=estado, regional=regional, search=search,
        limit=limit, offset=offset,
    )
    return [UsuarioListResponse.model_validate(u) for u in users]


@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
async def crear_usuario(
    data: UsuarioCreate,
    _: None = Depends(require_permission("usuarios:gestionar")),
    service: UsuarioService = Depends(_get_service),
) -> UsuarioResponse:
    """Create a new user with PII."""
    user = await service.crear(
        email=data.email,
        password=data.password,
        nombre=data.nombre,
        apellidos=data.apellidos,
        dni=data.dni,
        cuil=data.cuil,
        cbu=data.cbu,
        alias_cbu=data.alias_cbu,
        banco=data.banco,
        regional=data.regional,
        legajo=data.legajo,
        legajo_profesional=data.legajo_profesional,
        facturador=data.facturador,
    )
    # Return with decrypted PII for confirmation
    service._decrypt_pii(user)
    return UsuarioResponse.model_validate(user)


@router.get("/{user_id}", response_model=UsuarioResponse)
async def obtener_usuario(
    user_id: uuid.UUID,
    _: None = Depends(require_permission("usuarios:gestionar")),
    service: UsuarioService = Depends(_get_service),
) -> UsuarioResponse:
    """Get full user detail with decrypted PII."""
    user = await service.obtener(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UsuarioResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UsuarioResponse)
async def actualizar_usuario(
    user_id: uuid.UUID,
    data: UsuarioUpdate,
    _: None = Depends(require_permission("usuarios:gestionar")),
    service: UsuarioService = Depends(_get_service),
) -> UsuarioResponse:
    """Update user fields (partial). PII is re-encrypted on save."""
    update_kwargs = data.model_dump(exclude_unset=True)
    user = await service.actualizar(user_id, **update_kwargs)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    service._decrypt_pii(user)
    return UsuarioResponse.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def desactivar_usuario(
    user_id: uuid.UUID,
    _: None = Depends(require_permission("usuarios:gestionar")),
    service: UsuarioService = Depends(_get_service),
) -> None:
    """Soft-deactivate a user (sets estado=INACTIVO)."""
    user = await service.desactivar(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return None

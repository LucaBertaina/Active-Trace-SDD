"""API router for perfil (user profile) endpoints.

Allows the authenticated user to view and edit their own profile.
CUIL is read-only — the user cannot modify it via these endpoints.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.auth import CurrentUser
from app.schemas.perfil import PerfilResponse, PerfilUpdate
from app.services.perfil_service import PerfilService

router = APIRouter(prefix="/perfil", tags=["perfil"])


def _get_service(
    db: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> PerfilService:
    """Dependency factory for PerfilService."""
    return PerfilService(db, tenant_id=current_user.tenant_id)


@router.get("/", response_model=PerfilResponse)
async def obtener_perfil(
    _: None = Depends(require_permission("perfil:ver")),
    service: PerfilService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> PerfilResponse:
    """Get the authenticated user's full profile with decrypted PII."""
    user = await service.obtener_perfil(current_user.id)
    return PerfilResponse.model_validate(user)


@router.put("/", response_model=PerfilResponse)
async def actualizar_perfil(
    data: PerfilUpdate,
    _: None = Depends(require_permission("perfil:editar")),
    service: PerfilService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> PerfilResponse:
    """Update the authenticated user's editable profile fields.

    CUIL is read-only and will be ignored if provided.
    """
    user = await service.actualizar_perfil(current_user.id, data)
    return PerfilResponse.model_validate(user)

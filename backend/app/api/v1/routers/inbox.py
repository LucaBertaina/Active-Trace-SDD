"""API router for inbox (internal messaging) endpoints.

Provides endpoints for listing threads, reading thread detail,
creating new threads, and responding to existing ones.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_permission
from app.core.dependencies import get_db as get_session
from app.schemas.auth import CurrentUser
from app.schemas.inbox import (
    HiloCreate,
    HiloCreateResponse,
    HiloDetalle,
    HiloListResponse,
    MensajeCreate,
    MensajeCreateResponse,
)
from app.services.inbox_service import InboxService

router = APIRouter(prefix="/inbox", tags=["inbox"])


def _get_service(
    db: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> InboxService:
    """Dependency factory for InboxService."""
    return InboxService(db, tenant_id=current_user.tenant_id)


@router.get("/", response_model=list[HiloListResponse])
async def listar_hilos(
    _: None = Depends(require_permission("mensajeria:ver")),
    service: InboxService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[HiloListResponse]:
    """List all conversation threads where the user is a participant."""
    return await service.listar_hilos(current_user.id)


@router.get("/{hilo_id}", response_model=HiloDetalle)
async def obtener_hilo(
    hilo_id: uuid.UUID,
    _: None = Depends(require_permission("mensajeria:ver")),
    service: InboxService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> HiloDetalle:
    """Get thread detail with messages and mark unread ones as read."""
    return await service.obtener_hilo(hilo_id, current_user.id)


@router.post("/", response_model=HiloCreateResponse, status_code=status.HTTP_201_CREATED)
async def crear_hilo(
    data: HiloCreate,
    _: None = Depends(require_permission("mensajeria:enviar")),
    service: InboxService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> HiloCreateResponse:
    """Create a new conversation thread with an initial message.

    The authenticated user is automatically included as a participant.
    """
    return await service.crear_hilo(current_user.id, data)


@router.post(
    "/{hilo_id}/responder",
    response_model=MensajeCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def responder_hilo(
    hilo_id: uuid.UUID,
    data: MensajeCreate,
    _: None = Depends(require_permission("mensajeria:enviar")),
    service: InboxService = Depends(_get_service),
    current_user: CurrentUser = Depends(get_current_user),
) -> MensajeCreateResponse:
    """Respond to an existing conversation thread."""
    return await service.responder_hilo(hilo_id, current_user.id, data)

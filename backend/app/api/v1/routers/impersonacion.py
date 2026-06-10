"""Impersonación router — iniciar, finalizar y consultar estado.

Permite a usuarios con ``impersonacion:usar`` asumir la identidad de otro
usuario dentro del mismo tenant para realizar acciones en su nombre. Cada
operación queda registrada en el audit log.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pydantic import BaseModel, ConfigDict

from app.core.dependencies import get_current_user, get_db, require_permission
from app.core.impersonacion import (
    clear_impersonation,
    get_impersonated_user,
    set_impersonated_user,
)
from app.models.user import User
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository
from app.schemas.auth import CurrentUser
from app.services.audit_service import (
    AUDIT_IMPERSONACION_FINALIZAR,
    AUDIT_IMPERSONACION_INICIAR,
)

router = APIRouter(prefix="/impersonacion", tags=["impersonacion"])


# ══════════════════════════════════════════════════════════════════════════════
# Schemas
# ══════════════════════════════════════════════════════════════════════════════


class IniciarRequest(BaseModel):
    """POST /impersonacion/iniciar request body."""

    model_config = ConfigDict(extra="forbid")

    usuario_id: uuid.UUID


class IniciarResponse(BaseModel):
    """Successful impersonation start response."""

    model_config = ConfigDict(extra="forbid")

    detail: str = "Impersonación iniciada"
    impersonado_id: uuid.UUID


class FinalizarResponse(BaseModel):
    """Successful impersonation end response."""

    model_config = ConfigDict(extra="forbid")

    detail: str = "Impersonación finalizada"


class EstadoResponse(BaseModel):
    """GET /impersonacion/activo response."""

    model_config = ConfigDict(extra="forbid")

    activo: bool
    impersonado_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None


# ══════════════════════════════════════════════════════════════════════════════
# POST /impersonacion/iniciar
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/iniciar", response_model=IniciarResponse)
async def iniciar_impersonacion(
    body: IniciarRequest,
    current_user: CurrentUser = Depends(get_current_user),
    _: None = Depends(require_permission("impersonacion:usar")),
    db: AsyncSession = Depends(get_db),
):
    """Iniciar una sesión de impersonación sobre un usuario.

    El usuario autenticado debe tener el permiso ``impersonacion:usar``.
    El usuario destino debe:
    - Existir en el mismo tenant.
    - Estar en estado ``ACTIVO``.
    - No ser el mismo usuario autenticado.
    """
    # ── Validaciones ────────────────────────────────────────────────────
    if body.usuario_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes impersonarte a ti mismo",
        )

    result = await db.execute(
        select(User).where(
            User.id == body.usuario_id,
            User.tenant_id == current_user.tenant_id,
        )
    )
    target_user = result.scalars().first()

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    if target_user.estado != "ACTIVO":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El usuario está {target_user.estado.lower()}, no se puede impersonar",
        )

    # ── Iniciar impersonación ───────────────────────────────────────────
    set_impersonated_user(body.usuario_id)

    # ── Audit ───────────────────────────────────────────────────────────
    repo = AuditLogRepository(db)
    audit_entry = AuditLog(
        tenant_id=current_user.tenant_id,
        actor_id=current_user.id,
        accion=AUDIT_IMPERSONACION_INICIAR,
        detalle={"descripcion": f"Impersonación iniciada sobre {body.usuario_id}"},
        impersonado_id=body.usuario_id,
        ip="SYSTEM",
    )
    await repo.create(audit_entry)

    return IniciarResponse(impersonado_id=body.usuario_id)


# ══════════════════════════════════════════════════════════════════════════════
# POST /impersonacion/finalizar
# ══════════════════════════════════════════════════════════════════════════════


@router.post("/finalizar", response_model=FinalizarResponse)
async def finalizar_impersonacion(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Finalizar la sesión de impersonación activa.

    Si no hay una sesión activa, devuelve 400.
    """
    impersonado_id = get_impersonated_user()
    if impersonado_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay una sesión de impersonación activa",
        )

    clear_impersonation()

    # ── Audit ───────────────────────────────────────────────────────────
    repo = AuditLogRepository(db)
    audit_entry = AuditLog(
        tenant_id=current_user.tenant_id,
        actor_id=current_user.id,
        accion=AUDIT_IMPERSONACION_FINALIZAR,
        detalle={"descripcion": f"Impersonación finalizada sobre {impersonado_id}"},
        impersonado_id=impersonado_id,
        ip="SYSTEM",
    )
    await repo.create(audit_entry)

    return FinalizarResponse()


# ══════════════════════════════════════════════════════════════════════════════
# GET /impersonacion/activo
# ══════════════════════════════════════════════════════════════════════════════


@router.get("/activo", response_model=EstadoResponse)
async def estado_impersonacion(
    current_user: CurrentUser = Depends(get_current_user),
):
    """Consultar si hay una sesión de impersonación activa."""
    impersonado_id = get_impersonated_user()
    return EstadoResponse(
        activo=impersonado_id is not None,
        impersonado_id=impersonado_id,
        actor_id=current_user.id if impersonado_id is not None else None,
    )

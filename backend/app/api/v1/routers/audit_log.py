"""Audit log consulta router — GET /api/v1/audit-log.

Permite a usuarios con ``auditoria:consultar`` consultar el registro de
auditoría con filtros por acción, fechas, actor y paginación.
Siempre scoped al tenant del usuario autenticado.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db, require_permission
from app.repositories.audit_log_repository import AuditLogRepository
from app.schemas.auth import CurrentUser

router = APIRouter(prefix="/audit-log", tags=["audit-log"])


# ══════════════════════════════════════════════════════════════════════════════
# Schemas
# ══════════════════════════════════════════════════════════════════════════════


class AuditLogResponse(BaseModel):
    """Individual audit log entry returned by the API."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: uuid.UUID
    fecha_hora: datetime
    actor_id: uuid.UUID
    impersonado_id: uuid.UUID | None = None
    materia_id: uuid.UUID | None = None
    accion: str
    detalle: dict | None = None
    filas_afectadas: int = 0
    ip: str
    user_agent: str | None = None


class AuditLogListResponse(BaseModel):
    """Paginated response for audit log queries."""

    model_config = ConfigDict(extra="forbid")

    items: list[AuditLogResponse]
    total: int
    limit: int
    offset: int


# ══════════════════════════════════════════════════════════════════════════════
# GET /audit-log
# ══════════════════════════════════════════════════════════════════════════════


@router.get("", response_model=AuditLogListResponse)
async def listar_audit_log(
    accion: str | None = Query(None, description="Filter by exact action code"),
    actor_id: uuid.UUID | None = Query(None, description="Filter by actor UUID"),
    desde: str | None = Query(None, description="Start datetime (ISO 8601, inclusive)"),
    hasta: str | None = Query(None, description="End datetime (ISO 8601, inclusive)"),
    estado_actividad: str | None = Query(
        None, description='Filter by user status: "activo" or "inactivo"'
    ),
    limit: int = Query(50, ge=1, description="Max records (capped at 1000)"),
    offset: int = Query(0, ge=0, description="Records to skip"),
    current_user: CurrentUser = Depends(get_current_user),
    _: None = Depends(require_permission("auditoria:consultar")),
    db: AsyncSession = Depends(get_db),
):
    """List audit log entries scoped to the current tenant.

    Results are ordered by ``fecha_hora DESC`` (most recent first).
    """
    repo = AuditLogRepository(db)

    # Cap limit at 1000 (silently)
    effective_limit = min(limit, 1000)

    items = await repo.get_many(
        tenant_id=current_user.tenant_id,
        accion=accion,
        actor_id=actor_id,
        desde=desde,
        hasta=hasta,
        estado_actividad=estado_actividad,
        limit=effective_limit,
        offset=offset,
    )
    total = await repo.count(
        tenant_id=current_user.tenant_id,
        accion=accion,
        actor_id=actor_id,
        desde=desde,
        hasta=hasta,
        estado_actividad=estado_actividad,
    )

    return AuditLogListResponse(
        items=[AuditLogResponse.model_validate(item) for item in items],
        total=total,
        limit=effective_limit,
        offset=offset,
    )

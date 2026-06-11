"""Audit service — standardized audit log helper.

Provides the ``audit()`` async function that services call to register
a business action in the append-only ``AuditLog`` table.

Usage::

    from app.services.audit_service import audit, AUDIT_CALIFICACIONES_IMPORTAR

    await audit(
        db=db,
        accion=AUDIT_CALIFICACIONES_IMPORTAR,
        actor_id=current_user.id,
        tenant_id=current_user.tenant_id,
        detalle={"archivo": "notas.xlsx"},
        filas_afectadas=42,
    )
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

# ══════════════════════════════════════════════════════════════════════════════
# Standardised action code constants
# ══════════════════════════════════════════════════════════════════════════════

AUDIT_CALIFICACIONES_IMPORTAR = "CALIFICACIONES_IMPORTAR"
AUDIT_PADRON_CARGAR = "PADRON_CARGAR"
AUDIT_COMUNICACION_ENVIAR = "COMUNICACION_ENVIAR"
AUDIT_COMUNICACION_APROBAR = "COMUNICACION_APROBAR"
AUDIT_COMUNICACION_RECHAZAR = "COMUNICACION_RECHAZAR"
AUDIT_ASIGNACION_MODIFICAR = "ASIGNACION_MODIFICAR"
AUDIT_LIQUIDACION_CERRAR = "LIQUIDACION_CERRAR"
AUDIT_IMPERSONACION_INICIAR = "IMPERSONACION_INICIAR"
AUDIT_IMPERSONACION_FINALIZAR = "IMPERSONACION_FINALIZAR"
AUDIT_ANALISIS_CONSULTAR = "ANALISIS_CONSULTAR"


async def audit(
    *,
    accion: str,
    db: AsyncSession,
    actor_id: uuid.UUID,
    tenant_id: uuid.UUID,
    detalle: dict | None = None,
    filas_afectadas: int = 0,
    materia_id: uuid.UUID | None = None,
    impersonado_id: uuid.UUID | None = None,
    ip: str = "SYSTEM",
    user_agent: str | None = None,
) -> object:
    """Register a business action in the audit log.

    Args:
        accion: Standardised action code (use ``AUDIT_*`` constants).
        db: Active SQLAlchemy async session.
        actor_id: UUID of the real user performing the action.
        tenant_id: UUID of the tenant scope.
        detalle: Optional JSON-serialisable dict with action context.
        filas_afectadas: Number of records affected (default 0).
        materia_id: Optional subject context.
        impersonado_id: Optional — set when acting under impersonation.
        ip: Client IP (default ``"SYSTEM"`` for background jobs).
        user_agent: Optional User-Agent string.

    Returns:
        The created ``AuditLog`` instance.
    """
    from app.models.audit_log import AuditLog
    from app.repositories.audit_log_repository import AuditLogRepository

    repo = AuditLogRepository(db)

    entry = AuditLog(
        tenant_id=tenant_id,
        actor_id=actor_id,
        impersonado_id=impersonado_id,
        materia_id=materia_id,
        accion=accion,
        detalle=detalle,
        filas_afectadas=filas_afectadas,
        ip=ip,
        user_agent=user_agent,
    )

    return await repo.create(entry)


# Alias for backward compatibility with padron_service imports
registrar_audit = audit

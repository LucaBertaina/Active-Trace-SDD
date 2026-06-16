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
AUDIT_ENCUENTRO_SLOT_CREAR = "ENCUENTRO_SLOT_CREAR"
AUDIT_ENCUENTRO_INSTANCIA_MODIFICAR = "ENCUENTRO_INSTANCIA_MODIFICAR"
AUDIT_ENCUENTRO_EXPORTAR_HTML = "ENCUENTRO_EXPORTAR_HTML"
AUDIT_GUARDIA_CREAR = "GUARDIA_CREAR"
AUDIT_COLOQUIO_CONVOCATORIA_CREAR = "COLOQUIO_CONVOCATORIA_CREAR"
AUDIT_COLOQUIO_RESERVA_CREAR = "COLOQUIO_RESERVA_CREAR"
AUDIT_COLOQUIO_RESERVA_CANCELAR = "COLOQUIO_RESERVA_CANCELAR"
AUDIT_COLOQUIO_RESULTADO_REGISTRAR = "COLOQUIO_RESULTADO_REGISTRAR"
AUDIT_FACTURA_CAMBIAR_ESTADO = "FACTURA_CAMBIAR_ESTADO"
AUDIT_LIQUIDACION_CALCULAR = "LIQUIDACION_CALCULAR"
AUDIT_SALARIO_BASE_CREAR = "SALARIO_BASE_CREAR"
AUDIT_SALARIO_BASE_MODIFICAR = "SALARIO_BASE_MODIFICAR"
AUDIT_SALARIO_PLUS_CREAR = "SALARIO_PLUS_CREAR"
AUDIT_SALARIO_PLUS_MODIFICAR = "SALARIO_PLUS_MODIFICAR"
AUDIT_FECHA_ACADEMICA_CREAR = "FECHA_ACADEMICA_CREAR"
AUDIT_PROGRAMA_MATERIA_CREAR = "PROGRAMA_MATERIA_CREAR"
AUDIT_AVISO_PUBLICAR = "AVISO_PUBLICAR"
AUDIT_AVISO_CONFIRMAR = "AVISO_CONFIRMAR"
AUDIT_TAREA_CREAR = "TAREA_CREAR"
AUDIT_TAREA_ACTUALIZAR_ESTADO = "TAREA_ACTUALIZAR_ESTADO"
AUDIT_TAREA_COMENTAR = "TAREA_COMENTAR"
AUDIT_TAREA_DELEGAR = "TAREA_DELEGAR"
AUDIT_PERFIL_MODIFICAR = "PERFIL_MODIFICAR"
AUDIT_MENSAJE_ENVIAR = "MENSAJE_ENVIAR"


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

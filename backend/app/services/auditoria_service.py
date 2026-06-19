"""AuditoriaService — aggregated audit queries with scope (propio).

Service layer for the Panel de Interacciones del Sistema (F9.1) and
Log Completo de Auditoría (F9.2).

Encapsulates:
- Scope ``(propio)`` resolution via ``Asignacion`` for non-ADMIN users.
- Delegation to ``AuditLogRepository`` and ``ComunicacionRepository``.
"""

from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asignacion import Asignacion
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.comunicacion_repository import ComunicacionRepository


class AuditoriaService:
    """Service for aggregated audit queries with tenant and role scoping.

    Usage::

        svc = AuditoriaService(db, tenant_id, usuario_id, roles_usuario)
        acciones = await svc.get_acciones_por_dia()
    """

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        usuario_id: uuid.UUID,
        roles_usuario: list[str],
    ) -> None:
        self.db = db
        self.tenant_id = tenant_id
        self.usuario_id = usuario_id
        self.es_admin = "ADMIN" in roles_usuario

    async def _resolve_materias_scope(self) -> list[uuid.UUID] | None:
        """Resolve materias scope for the current user.

        Returns:
            ``None`` for ADMIN (no filter — all materias visible).
            List of ``materia_id`` UUIDs for non-ADMIN users based on
            their ``Asignacion`` records.
        """
        if self.es_admin:
            return None

        query = select(Asignacion.materia_id).where(
            Asignacion.tenant_id == self.tenant_id,
            Asignacion.usuario_id == self.usuario_id,
            Asignacion.materia_id.isnot(None),
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_acciones_por_dia(
        self,
        desde: str | None = None,
        hasta: str | None = None,
        materia_id: uuid.UUID | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list[dict]:
        """Get actions grouped by day, scoped to tenant and user's materias."""
        materia_ids = await self._resolve_materias_scope()
        if materia_ids is not None and materia_id is not None:
            # User-specified materia_id is additive on top of scope
            materia_ids = [m_id for m_id in materia_ids if m_id == materia_id]
        elif materia_id is not None and materia_ids is None:
            materia_ids = [materia_id]

        return await AuditLogRepository(self.db).get_actions_per_day(
            tenant_id=self.tenant_id,
            materia_ids=materia_ids,
            desde=desde,
            hasta=hasta,
            actor_id=actor_id,
        )

    async def get_estado_comunicaciones(
        self,
        desde: str | None = None,
        hasta: str | None = None,
        materia_id: uuid.UUID | None = None,
        enviado_por: uuid.UUID | None = None,
    ) -> list[dict]:
        """Get communication status distribution (pivoted), scoped to user's materias."""
        materia_ids = await self._resolve_materias_scope()
        if materia_ids is not None and materia_id is not None:
            materia_ids = [m_id for m_id in materia_ids if m_id == materia_id]
        elif materia_id is not None and materia_ids is None:
            materia_ids = [materia_id]

        rows = await ComunicacionRepository(self.db).get_status_distribution(
            tenant_id=self.tenant_id,
            materia_ids=materia_ids,
            desde=desde,
            hasta=hasta,
            enviado_por=enviado_por,
        )

        # Pivot flat rows (one per estado) into grouped rows (one per docente×materia)
        pivoted: dict[tuple[uuid.UUID, uuid.UUID | None], dict] = {}
        for row in rows:
            key = (row["enviado_por"], row["materia_id"])
            if key not in pivoted:
                pivoted[key] = {
                    "docente": row["docente_nombre"],
                    "materia": row["materia_nombre"] or "—",
                    "pendientes": 0,
                    "enviados": 0,
                    "errores": 0,
                    "totales": 0,
                }
            estado = row["estado"]
            pivoted[key]["totales"] += row["total"]
            if estado == "PENDIENTE":
                pivoted[key]["pendientes"] += row["total"]
            elif estado == "ENVIADO":
                pivoted[key]["enviados"] += row["total"]
            elif estado == "ERROR":
                pivoted[key]["errores"] += row["total"]

        return list(pivoted.values())

    async def get_interacciones(
        self,
        desde: str | None = None,
        hasta: str | None = None,
        materia_id: uuid.UUID | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list[dict]:
        """Get usage interactions grouped by actor×materia×action."""
        materia_ids = await self._resolve_materias_scope()
        if materia_ids is not None and materia_id is not None:
            materia_ids = [m_id for m_id in materia_ids if m_id == materia_id]
        elif materia_id is not None and materia_ids is None:
            materia_ids = [materia_id]

        return await AuditLogRepository(self.db).get_interactions_by_docente_materia(
            tenant_id=self.tenant_id,
            materia_ids=materia_ids,
            desde=desde,
            hasta=hasta,
            actor_id=actor_id,
        )

    async def get_ultimas_acciones(
        self,
        limit: int = 200,
        desde: str | None = None,
        hasta: str | None = None,
        materia_id: uuid.UUID | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list:
        """Get the most recent audit log entries, scoped to user's materias.

        Returns:
            List of ``AuditLog`` ORM instances (not dicts), suitable for
            ``AuditLogResponse.model_validate()``.
        """
        materia_ids = await self._resolve_materias_scope()
        if materia_ids is not None and materia_id is not None:
            materia_ids = [m_id for m_id in materia_ids if m_id == materia_id]
        elif materia_id is not None and materia_ids is None:
            materia_ids = [materia_id]

        return await AuditLogRepository(self.db).get_recent_actions(
            tenant_id=self.tenant_id,
            materia_ids=materia_ids,
            desde=desde,
            hasta=hasta,
            actor_id=actor_id,
            limit=limit,
        )

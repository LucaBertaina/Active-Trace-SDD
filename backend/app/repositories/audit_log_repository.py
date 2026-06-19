"""AuditLog repository — append-only, read-only access.

This repository intentionally does NOT inherit from ``BaseRepository``
because:

- **No soft delete**: ``BaseRepository`` has ``soft_delete()`` which would
  be dangerous for an append-only audit log.
- **No update**: ``BaseRepository`` has ``update()`` — audit records must
  never be modified.
- **No tenant scope mixin**: the repository uses an explicit ``tenant_id``
  parameter for ``get_many()`` rather than requiring constructor-level
  tenant scope.

Only three operations are exposed:

- ``create()`` — persist a new audit entry.
- ``get()`` — retrieve a single entry by id.
- ``get_many()`` — list entries with optional filters, pagination, and
  ``(tenant_id, fecha_hora DESC)`` ordering.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Select, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.enums import EstadoUsuario
from app.models.materia import Materia
from app.models.user import User


class AuditLogRepository:
    """Append-only repository for ``AuditLog`` entries.

    Usage::

        repo = AuditLogRepository(session)
        entry = await repo.create(audit_log_instance)
        found = await repo.get(entry.id)
        results = await repo.get_many(tenant_id=..., limit=50)
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ── Write (append-only) ──────────────────────────────────────────────

    async def create(self, entity: AuditLog) -> AuditLog:
        """Persist a new ``AuditLog`` entry and return it with generated fields."""
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    # ── Read ─────────────────────────────────────────────────────────────

    async def get(self, id: uuid.UUID) -> AuditLog | None:
        """Retrieve a single audit entry by its UUID primary key.

        Returns ``None`` if the entry does not exist.
        """
        query = select(AuditLog).where(AuditLog.id == id)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_many(
        self,
        *,
        tenant_id: uuid.UUID,
        accion: str | None = None,
        actor_id: uuid.UUID | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        estado_actividad: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLog]:
        """Retrieve audit log entries scoped to a tenant with optional filters.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            accion: Optional filter by exact action code.
            actor_id: Optional filter by actor UUID.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            estado_actividad: Optional filter by user status (``"activo"``
                or ``"inactivo"``). Requires JOIN with ``user`` table.
            limit: Maximum records to return (default 50, max 1000).
            offset: Number of records to skip (default 0).

        Returns:
            List of ``AuditLog`` entries ordered by ``fecha_hora DESC``.
        """
        query = self._build_list_query(
            tenant_id=tenant_id,
            accion=accion,
            actor_id=actor_id,
            desde=desde,
            hasta=hasta,
            materia_ids=None,
            estado_actividad=estado_actividad,
        )
        query = query.order_by(desc(AuditLog.fecha_hora))
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count(
        self,
        *,
        tenant_id: uuid.UUID,
        accion: str | None = None,
        actor_id: uuid.UUID | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        estado_actividad: str | None = None,
    ) -> int:
        """Count audit log entries matching the given filters.

        Args:
            Same as ``get_many()`` (minus limit/offset).

        Returns:
            Total number of matching entries.
        """
        query = self._build_list_query(
            tenant_id=tenant_id,
            accion=accion,
            actor_id=actor_id,
            desde=desde,
            hasta=hasta,
            estado_actividad=estado_actividad,
        )
        query = select(func.count()).select_from(query.subquery())
        result = await self.session.execute(query)
        return result.scalar_one()

    # ── Aggregation queries (C-19) ───────────────────────────────────────

    async def get_actions_per_day(
        self,
        *,
        tenant_id: uuid.UUID,
        materia_ids: list[uuid.UUID] | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list[dict]:
        """Group audit log entries by calendar day, with optional filters.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            materia_ids: Optional list of materia UUIDs to filter by.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            actor_id: Optional filter by actor UUID.

        Returns:
            List of dicts with ``fecha`` (date) and ``total`` (int),
            ordered by ``fecha DESC``.
        """
        query = select(
            func.date(AuditLog.fecha_hora).label("fecha"),
            func.count().label("total"),
        ).where(AuditLog.tenant_id == tenant_id)

        if materia_ids is not None:
            query = query.where(AuditLog.materia_id.in_(materia_ids))
        if actor_id is not None:
            query = query.where(AuditLog.actor_id == actor_id)
        if desde is not None:
            desde_dt = datetime.fromisoformat(desde)
            query = query.where(AuditLog.fecha_hora >= desde_dt)
        if hasta is not None:
            hasta_dt = datetime.fromisoformat(hasta)
            query = query.where(AuditLog.fecha_hora <= hasta_dt)

        query = query.group_by(func.date(AuditLog.fecha_hora))
        query = query.order_by(desc("fecha"))

        result = await self.session.execute(query)
        rows = result.all()
        return [{"fecha": row.fecha, "total": row.total} for row in rows]

    async def get_interactions_by_docente_materia(
        self,
        *,
        tenant_id: uuid.UUID,
        materia_ids: list[uuid.UUID] | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list[dict]:
        """Group audit log entries by actor, materia and action.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            materia_ids: Optional list of materia UUIDs to filter by.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            actor_id: Optional filter by actor UUID.

        Returns:
            List of dicts with ``actor_id``, ``materia_id``, ``accion``
            and ``total`` (int), ordered by actor_id, materia_id, total DESC.
        """
        query = select(
            AuditLog.actor_id,
            AuditLog.materia_id,
            AuditLog.accion,
            func.count().label("total"),
            User.nombre.label("actor_nombre"),
            User.apellidos.label("actor_apellidos"),
            Materia.nombre.label("materia_nombre"),
        ).join(User, AuditLog.actor_id == User.id) \
         .outerjoin(Materia, AuditLog.materia_id == Materia.id) \
         .where(AuditLog.tenant_id == tenant_id)

        if materia_ids is not None:
            query = query.where(AuditLog.materia_id.in_(materia_ids))
        if actor_id is not None:
            query = query.where(AuditLog.actor_id == actor_id)
        if desde is not None:
            desde_dt = datetime.fromisoformat(desde)
            query = query.where(AuditLog.fecha_hora >= desde_dt)
        if hasta is not None:
            hasta_dt = datetime.fromisoformat(hasta)
            query = query.where(AuditLog.fecha_hora <= hasta_dt)

        query = query.group_by(AuditLog.actor_id, AuditLog.materia_id, AuditLog.accion,
                               User.nombre, User.apellidos, Materia.nombre)
        query = query.order_by(AuditLog.actor_id, AuditLog.materia_id, desc("total"))

        result = await self.session.execute(query)
        rows = result.all()
        return [
            {
                "actor_id": row.actor_id,
                "materia_id": row.materia_id,
                "accion": row.accion,
                "total": row.total,
                "actor_nombre": f"{row.actor_nombre} {row.actor_apellidos}".strip(),
                "materia_nombre": row.materia_nombre,
            }
            for row in rows
        ]

    async def get_recent_actions(
        self,
        *,
        tenant_id: uuid.UUID,
        materia_ids: list[uuid.UUID] | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        actor_id: uuid.UUID | None = None,
        limit: int = 200,
    ) -> list[AuditLog]:
        """Retrieve the most recent audit log entries.

        Reuses ``_build_list_query`` with materia_ids support.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            materia_ids: Optional list of materia UUIDs to filter by.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            actor_id: Optional filter by actor UUID.
            limit: Maximum entries to return (default 200, capped at 1000).

        Returns:
            List of ``AuditLog`` entries ordered by ``fecha_hora DESC``.
        """
        query = self._build_list_query(
            tenant_id=tenant_id,
            actor_id=actor_id,
            desde=desde,
            hasta=hasta,
            materia_ids=materia_ids,
        )
        query = query.order_by(desc(AuditLog.fecha_hora))
        effective_limit = min(limit, 1000)
        query = query.limit(effective_limit)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    # ── Internal helpers ─────────────────────────────────────────────────

    def _build_list_query(
        self,
        *,
        tenant_id: uuid.UUID,
        accion: str | None = None,
        actor_id: uuid.UUID | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        materia_ids: list[uuid.UUID] | None = None,
        estado_actividad: str | None = None,
    ) -> Select:
        """Build a ``SELECT`` query with tenant scope and optional filters.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            accion: Optional filter by exact action code.
            actor_id: Optional filter by actor UUID.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            materia_ids: Optional list of materia UUIDs to filter by.
            estado_actividad: Optional filter by user status (``"activo"``
                or ``"inactivo"``). Requires JOIN with ``user`` table.
        """
        query = select(AuditLog).where(AuditLog.tenant_id == tenant_id)

        if accion is not None:
            query = query.where(AuditLog.accion == accion)
        if actor_id is not None:
            query = query.where(AuditLog.actor_id == actor_id)
        if desde is not None:
            desde_dt = datetime.fromisoformat(desde)
            query = query.where(AuditLog.fecha_hora >= desde_dt)
        if hasta is not None:
            hasta_dt = datetime.fromisoformat(hasta)
            query = query.where(AuditLog.fecha_hora <= hasta_dt)
        if materia_ids is not None:
            query = query.where(AuditLog.materia_id.in_(materia_ids))
        if estado_actividad is not None:
            query = query.join(User, AuditLog.actor_id == User.id)
            if estado_actividad == "activo":
                query = query.where(User.estado == EstadoUsuario.ACTIVO)
            elif estado_actividad == "inactivo":
                query = query.where(User.estado == EstadoUsuario.INACTIVO)

        return query


__all__ = ["AuditLogRepository"]

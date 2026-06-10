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
from datetime import datetime

from sqlalchemy import Select, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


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
        )
        query = select(func.count()).select_from(query.subquery())
        result = await self.session.execute(query)
        return result.scalar_one()

    # ── Internal helpers ─────────────────────────────────────────────────

    def _build_list_query(
        self,
        *,
        tenant_id: uuid.UUID,
        accion: str | None = None,
        actor_id: uuid.UUID | None = None,
        desde: str | None = None,
        hasta: str | None = None,
    ) -> Select:
        """Build a ``SELECT`` query with tenant scope and optional filters."""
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

        return query


__all__ = ["AuditLogRepository"]

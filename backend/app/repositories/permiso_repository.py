"""PermisoRepository — access to the global permission catalog.

Permiso is a global model (no ``tenant_id``) so this repository does NOT
inherit from ``BaseRepository`` (which enforces tenant-scoped queries).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permiso import Permiso


class PermisoRepository:
    """Repository for the global ``Permiso`` entity (no tenant scope)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(self, modulo: str | None = None) -> list[Permiso]:
        """Return all active permissions, optionally filtered by module.

        Args:
            modulo: If provided, only return permissions in this module.
        """
        query = select(Permiso).where(
            Permiso.is_active.is_(True),
            Permiso.deleted_at.is_(None),
        )
        if modulo is not None:
            query = query.where(Permiso.modulo == modulo)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_by_id(self, id: uuid.UUID) -> Permiso | None:
        """Look up a permission by its UUID primary key."""
        query = select(Permiso).where(
            Permiso.id == id,
            Permiso.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_codigo(self, codigo: str) -> Permiso | None:
        """Look up an active permission by its unique codigo."""
        query = select(Permiso).where(
            Permiso.codigo == codigo,
            Permiso.is_active.is_(True),
            Permiso.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_modulo(self, modulo: str) -> list[Permiso]:
        """Return all active permissions in a given module."""
        query = select(Permiso).where(
            Permiso.modulo == modulo,
            Permiso.is_active.is_(True),
            Permiso.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

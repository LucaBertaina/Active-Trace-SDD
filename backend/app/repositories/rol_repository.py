"""RolRepository — access to the global role catalog.

Rol is a global model (no ``tenant_id``) so this repository does NOT
inherit from ``BaseRepository`` (which enforces tenant-scoped queries).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rol import Rol


class RolRepository:
    """Repository for the global ``Rol`` entity (no tenant scope)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(self) -> list[Rol]:
        """Return all active (non-deleted) roles."""
        query = select(Rol).where(
            Rol.is_active.is_(True),
            Rol.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_by_id(self, id: uuid.UUID) -> Rol | None:
        """Look up a role by its UUID primary key."""
        query = select(Rol).where(
            Rol.id == id,
            Rol.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_nombre(self, nombre: str) -> Rol | None:
        """Look up an active role by its name."""
        query = select(Rol).where(
            Rol.nombre == nombre,
            Rol.is_active.is_(True),
            Rol.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

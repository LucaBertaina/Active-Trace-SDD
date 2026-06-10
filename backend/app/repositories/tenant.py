"""Tenant repository — root-entity access with slug and active-tenant lookups.

``Tenant`` is the root of the multi-tenant hierarchy and does **not** carry a
``tenant_id``.  Therefore ``TenantRepository`` disables tenant-scope filtering
by passing ``tenant_id=None`` to ``BaseRepository``.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.repositories.base import BaseRepository


class TenantRepository(BaseRepository[Tenant]):
    """Repository for the root ``Tenant`` entity (no tenant scope)."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, tenant_id=None)

    @property
    def _model(self) -> type[Tenant]:
        return Tenant

    def _apply_tenant_scope(self, query: Select, tenant_id: uuid.UUID | None = None) -> Select:
        """Tenant is the root — no tenant scope filter is applied."""
        return query

    # ── Custom query methods ─────────────────────────────────────────────

    async def get_by_slug(self, slug: str) -> Tenant | None:
        """Look up an active (non-deleted) tenant by its slug."""
        query = select(Tenant).where(
            Tenant.slug == slug,
            Tenant.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_active(self) -> list[Tenant]:
        """Return all active, non-deleted tenants."""
        query = select(Tenant).where(
            Tenant.is_active.is_(True),
            Tenant.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

"""User repository — tenant-scoped CRUD with email-hash lookup.

``UserRepository`` extends ``BaseRepository[User]``, inheriting tenant-scoped
read/write operations and soft delete.  Email lookup uses ``hash_email()`` for
deterministic matching.
"""

from __future__ import annotations

import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager

from app.core.security import hash_email
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Tenant-scoped repository for the ``User`` entity.

    Usage::

        repo = UserRepository(session, tenant_id=tenant.id)
        user = await repo.find_by_email(tenant.id, "user@example.com")
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id=tenant_id)

    @property
    def _model(self) -> type[User]:
        return User

    # ── Custom query methods ─────────────────────────────────────────────

    async def find_by_email(self, tenant_id: uuid.UUID, email: str) -> User | None:
        """Look up an active (non-deleted) user by email within a tenant.

        The lookup uses ``hash_email()`` so it is case-insensitive and
        whitespace-normalised.

        Args:
            tenant_id: The tenant to scope the search to.
            email: The email address to search for.

        Returns:
            The matching ``User`` or ``None``.
        """
        eh = hash_email(email)
        query = (
            select(User)
            .where(
                User.tenant_id == tenant_id,
                User.email_hash == eh,
                User.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def find_by_id(self, user_id: uuid.UUID) -> User | None:
        """Look up an active (non-deleted) user by primary key.

        This is a tenant-scoped wrapper around ``BaseRepository.get()``.
        """
        return await self.get(user_id)

    async def find_by_legajo(self, legajo: str) -> User | None:
        """Look up an active user by legajo within the current tenant scope.

        Args:
            legajo: The legajo (file number) to search for.

        Returns:
            The matching ``User`` or ``None``.
        """
        query = select(User).where(
            User.legajo == legajo,
            User.deleted_at.is_(None),
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_many_with_filters(
        self,
        *,
        estado: str | None = None,
        regional: str | None = None,
        search: str | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[User]:
        """Retrieve users with optional filtering and text search.

        Args:
            estado: Filter by user estado (ACTIVO/INACTIVO).
            regional: Filter by regional/office location.
            search: Full-text search across nombre, apellidos, email_hash.
            include_deleted: If True, include soft-deleted records.
            limit: Maximum number of records to return.
            offset: Number of records to skip.

        Returns:
            List of matching ``User`` instances.
        """
        query = select(User)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        if estado is not None:
            query = query.where(User.estado == estado)
        if regional is not None:
            query = query.where(User.regional == regional)
        if search is not None:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    User.nombre.ilike(pattern),
                    User.apellidos.ilike(pattern),
                    User.email_hash.ilike(pattern),
                )
            )
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def update_pii(self, user: User) -> User:
        """Persist changes to PII fields for an existing user.

        This is a thin wrapper around ``update()`` for semantic clarity.

        Args:
            user: The user entity with updated PII fields (already encrypted).

        Returns:
            The updated ``User`` instance.
        """
        return await self.update(user)


__all__ = ["UserRepository"]

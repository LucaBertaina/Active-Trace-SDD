"""Abstract base repository — generic CRUD with multi-tenant scope and soft delete.

Every domain repository inherits from ``BaseRepository``, which enforces:

- **Tenant isolation**: all read queries filter by ``tenant_id`` by default.
- **Soft delete**: ``get()`` and ``get_many()`` exclude soft-deleted records
  (``deleted_at IS NULL``) unless ``include_deleted=True``.
- **No hard delete**: only ``soft_delete()`` is available — it sets ``deleted_at``.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(ABC, Generic[ModelT]):
    """Generic repository with tenant-scoped CRUD and soft delete.

    Usage::

        class UserRepository(BaseRepository[User]):
            @property
            def _model(self) -> type[User]:
                return User
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        self.session = session
        self._tenant_id = tenant_id

    # ── Abstract ──────────────────────────────────────────────────────────

    @property
    @abstractmethod
    def _model(self) -> type[ModelT]:
        """Return the SQLAlchemy model class this repository manages."""
        ...

    # ── Tenant scope ──────────────────────────────────────────────────────

    def _apply_tenant_scope(self, query: Select, tenant_id: uuid.UUID | None = None) -> Select:
        """Apply tenant_id filter to *query* if a tenant scope is active.

        Called by ``get()``, ``get_many()``, and indirectly by ``soft_delete()``.
        Subclasses that manage root entities (e.g. ``Tenant``) may override to
        skip the filter.
        """
        tid = tenant_id if tenant_id is not None else self._tenant_id
        if tid is not None and hasattr(self._model, "tenant_id"):
            query = query.where(self._model.tenant_id == tid)  # type: ignore[union-attr]
        return query

    # ── Read ──────────────────────────────────────────────────────────────

    async def get(self, id: uuid.UUID, *, include_deleted: bool = False) -> ModelT | None:
        """Retrieve a single entity by its UUID primary key.

        Returns ``None`` if the record does not exist, belongs to another
        tenant, or is soft-deleted (unless ``include_deleted=True``).
        """
        query = select(self._model).where(self._model.id == id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_many(
        self,
        *,
        filters: dict | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ModelT]:
        """Retrieve multiple entities with optional filtering and pagination.

        Args:
            filters: Column-value pairs to filter by (AND).
            include_deleted: If ``True``, include soft-deleted records.
            limit: Maximum number of records to return.
            offset: Number of records to skip.
        """
        query = select(self._model)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        if filters:
            for key, value in filters.items():
                query = query.where(getattr(self._model, key) == value)
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    # ── Write ─────────────────────────────────────────────────────────────

    async def create(self, entity: ModelT) -> ModelT:
        """Persist a new entity and return it with generated fields populated."""
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def update(self, entity: ModelT) -> ModelT:
        """Persist changes to an existing entity.

        If a tenant scope is active, verifies the entity's ``tenant_id``
        matches the repository's scope.
        """
        if self._tenant_id is not None and hasattr(entity, "tenant_id"):
            if entity.tenant_id != self._tenant_id:  # type: ignore[union-attr]
                raise ValueError("Entity does not belong to this tenant")
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def soft_delete(self, id: uuid.UUID) -> None:
        """Soft-delete a record by setting ``deleted_at`` to the current time.

        Idempotent: calling ``soft_delete()`` on an already-deleted record
        is a no-op (no error raised).
        """
        entity = await self.get(id, include_deleted=True)
        if entity is not None and entity.deleted_at is None:  # type: ignore[union-attr]
            entity.deleted_at = func.now()  # type: ignore[union-attr]
            await self.session.flush()

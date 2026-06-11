"""EntradaPadronRepository — tenant-scoped CRUD for individual padron entries.

Extends ``BaseRepository[EntradaPadron]`` with bulk insert support
and email-based lookups.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.padron import EntradaPadron
from app.repositories.base import BaseRepository


class EntradaPadronRepository(BaseRepository[EntradaPadron]):
    """Repository for ``EntradaPadron`` entities with tenant isolation."""

    @property
    def _model(self) -> type[EntradaPadron]:
        return EntradaPadron

    async def bulk_create(self, entries: list[EntradaPadron]) -> list[EntradaPadron]:
        """Insert multiple entries in a single flush (batch insert).

        Args:
            entries: List of unsaved ``EntradaPadron`` instances.

        Returns:
            The list of persisted entries with generated fields populated.
        """
        self.session.add_all(entries)
        await self.session.flush()
        for entry in entries:
            await self.session.refresh(entry)
        return entries

    async def find_by_email_hash(
        self, email_hash: str, *,
        include_deleted: bool = False,
    ) -> tuple[list[EntradaPadron], int]:
        """Find entries by their email hash.

        Args:
            email_hash: SHA-256 hex digest of the normalized email.
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            Tuple of (entries list, total count).
        """
        from sqlalchemy import func as sa_func

        count_query = (
            select(sa_func.count(self._model.id))  # type: ignore[arg-type]
            .where(self._model.email_hash == email_hash)  # type: ignore[union-attr]
        )
        count_query = self._apply_tenant_scope(count_query)
        if not include_deleted:
            count_query = count_query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        count_result = await self.session.execute(count_query)
        total = count_result.scalar_one()

        query = (
            select(self._model)
            .where(self._model.email_hash == email_hash)  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all()), total

    async def get_entradas_activas(
        self,
        materia_id: uuid.UUID,
        cohorte_id: uuid.UUID,
    ) -> list[EntradaPadron]:
        """Return ``EntradaPadron`` entries from the active version for a
        (materia, cohorte) pair.

        Args:
            materia_id: The subject UUID.
            cohorte_id: The cohort UUID.

        Returns:
            List of ``EntradaPadron`` instances from the active version.
        """
        from app.models.padron import VersionPadron

        query = (
            select(self._model)
            .join(VersionPadron, self._model.version_id == VersionPadron.id)
            .where(
                VersionPadron.materia_id == materia_id,
                VersionPadron.cohorte_id == cohorte_id,
                VersionPadron.activa.is_(True),
                VersionPadron.deleted_at.is_(None),
                self._model.deleted_at.is_(None),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_by_version(self, version_id: uuid.UUID) -> int:
        """Count entries belonging to a version."""
        from sqlalchemy import func

        query = (
            select(func.count(self._model.id))  # type: ignore[arg-type]
            .where(
                self._model.version_id == version_id,  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.scalar_one()  # type: ignore[return-value]

    async def get_by_version(
        self, version_id: uuid.UUID, *,
        page: int = 1, page_size: int = 100,
    ) -> tuple[list[EntradaPadron], int]:
        """Return paginated entries for a version."""
        from sqlalchemy import func as sa_func

        count_query = (
            select(sa_func.count(self._model.id))  # type: ignore[arg-type]
            .where(
                self._model.version_id == version_id,  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
        )
        count_query = self._apply_tenant_scope(count_query)
        count_result = await self.session.execute(count_query)
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        query = (
            select(self._model)
            .where(
                self._model.version_id == version_id,  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
            .order_by(self._model.nombre, self._model.apellidos)  # type: ignore[union-attr]
            .offset(offset)
            .limit(page_size)
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all()), total


__all__ = [
    "EntradaPadronRepository",
]

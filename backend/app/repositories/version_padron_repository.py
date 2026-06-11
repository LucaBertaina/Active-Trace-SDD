"""VersionPadronRepository — tenant-scoped CRUD for versioned padron snapshots.

Extends ``BaseRepository[VersionPadron]`` with methods for querying the
active version, deactivating older versions, and scoped filtering.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select, update

from app.models.padron import VersionPadron
from app.repositories.base import BaseRepository


class VersionPadronRepository(BaseRepository[VersionPadron]):
    """Repository for ``VersionPadron`` entities with tenant isolation."""

    @property
    def _model(self) -> type[VersionPadron]:
        return VersionPadron

    async def get_active(
        self, materia_id: uuid.UUID, cohorte_id: uuid.UUID,
    ) -> VersionPadron | None:
        """Return the currently active version for a (materia, cohorte) pair.

        Returns ``None`` if no active version exists.
        """
        query = (
            select(self._model)
            .where(
                self._model.materia_id == materia_id,  # type: ignore[union-attr]
                self._model.cohorte_id == cohorte_id,  # type: ignore[union-attr]
                self._model.activa.is_(True),  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_materia(
        self, materia_id: uuid.UUID, cohorte_id: uuid.UUID | None = None,
        *, include_deleted: bool = False,
    ) -> list[VersionPadron]:
        """Return all versions for a materia, ordered by creation date DESC."""
        query = (
            select(self._model)
            .where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
            .order_by(self._model.created_at.desc())  # type: ignore[union-attr]
        )
        if cohorte_id is not None:
            query = query.where(self._model.cohorte_id == cohorte_id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def deactivate_others(
        self, materia_id: uuid.UUID, cohorte_id: uuid.UUID,
        exclude_version_id: uuid.UUID,
    ) -> int:
        """Set ``activa=False`` on all active versions for the materia×cohorte
        except the one specified.

        Returns the number of versions deactivated.
        """
        stmt = (
            update(self._model)
            .where(
                self._model.materia_id == materia_id,  # type: ignore[union-attr]
                self._model.cohorte_id == cohorte_id,  # type: ignore[union-attr]
                self._model.activa.is_(True),  # type: ignore[union-attr]
                self._model.id != exclude_version_id,  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
            .values(activa=False)
        )
        stmt = self._apply_tenant_scope(stmt)
        result = await self.session.execute(stmt)
        return result.rowcount  # type: ignore[return-value]


__all__ = [
    "VersionPadronRepository",
]

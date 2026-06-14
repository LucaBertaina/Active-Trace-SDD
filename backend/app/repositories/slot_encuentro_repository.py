"""SlotEncuentroRepository — tenant-scoped CRUD for SlotEncuentro entities.

Extends ``BaseRepository[SlotEncuentro]`` with domain-specific query
methods for finding slots by materia and other criteria.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.slot_encuentro import SlotEncuentro
from app.repositories.base import BaseRepository


class SlotEncuentroRepository(BaseRepository[SlotEncuentro]):
    """Repository for ``SlotEncuentro`` entities with tenant isolation."""

    @property
    def _model(self) -> type[SlotEncuentro]:
        return SlotEncuentro

    async def get_by_materia(
        self,
        materia_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[SlotEncuentro]:
        """Return all slots for a given materia within the current tenant scope."""
        query = select(self._model).where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        query = query.order_by(self._model.created_at)  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = ["SlotEncuentroRepository"]

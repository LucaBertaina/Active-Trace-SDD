"""CohorteRepository — tenant-scoped CRUD for Cohorte entities.

Extends ``BaseRepository[Cohorte]`` with a ``get_by_carrera()`` method
to filter cohortes by their parent carrera.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.cohorte import Cohorte
from app.repositories.base import BaseRepository


class CohorteRepository(BaseRepository[Cohorte]):
    """Repository for ``Cohorte`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Cohorte]:
        return Cohorte

    async def get_by_carrera(
        self,
        carrera_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[Cohorte]:
        """Return all cohortes for a given carrera within the current tenant."""
        query = select(self._model).where(self._model.carrera_id == carrera_id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = [
    "CohorteRepository",
]

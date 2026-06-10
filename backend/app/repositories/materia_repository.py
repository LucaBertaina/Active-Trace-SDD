"""MateriaRepository — tenant-scoped CRUD for Materia entities.

Extends ``BaseRepository[Materia]`` with a ``find_by_codigo()`` method
for looking up materias by their subject code.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.materia import Materia
from app.repositories.base import BaseRepository


class MateriaRepository(BaseRepository[Materia]):
    """Repository for ``Materia`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Materia]:
        return Materia

    async def find_by_codigo(
        self,
        codigo: str,
        *,
        include_deleted: bool = False,
    ) -> Materia | None:
        """Find a materia by its codigo within the current tenant scope."""
        query = select(self._model).where(self._model.codigo == codigo)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()


__all__ = [
    "MateriaRepository",
]

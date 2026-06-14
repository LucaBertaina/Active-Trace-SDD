"""ProgramaMateriaRepository — tenant-scoped CRUD for ProgramaMateria.

Extends ``BaseRepository[ProgramaMateria]`` with filtering methods for
materia, carrera, and cohorte.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.programa_materia import ProgramaMateria
from app.repositories.base import BaseRepository


class ProgramaMateriaRepository(BaseRepository[ProgramaMateria]):
    """Repository for ``ProgramaMateria`` entities with tenant isolation."""

    @property
    def _model(self) -> type[ProgramaMateria]:
        return ProgramaMateria

    async def get_many_filtered(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProgramaMateria]:
        """Return programs with optional filters, ordered by cargado_at desc."""
        query = select(self._model)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]

        if materia_id is not None:
            query = query.where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        if carrera_id is not None:
            query = query.where(self._model.carrera_id == carrera_id)  # type: ignore[union-attr]
        if cohorte_id is not None:
            query = query.where(self._model.cohorte_id == cohorte_id)  # type: ignore[union-attr]

        query = query.order_by(self._model.cargado_at.desc())  # type: ignore[union-attr]
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = ["ProgramaMateriaRepository"]

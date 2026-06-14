"""EvaluacionRepository — tenant-scoped CRUD for Evaluacion entities.

Extends ``BaseRepository[Evaluacion]`` with domain-specific query methods
for filtering by materia, cohorte, tipo, and retrieving metrics (convocados,
reservas, cupos).
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.enums import TipoEvaluacion
from app.models.evaluacion import Evaluacion
from app.repositories.base import BaseRepository


class EvaluacionRepository(BaseRepository[Evaluacion]):
    """Repository for ``Evaluacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Evaluacion]:
        return Evaluacion

    async def get_many_filtered(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        tipo: TipoEvaluacion | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Evaluacion]:
        """Return evaluaciones with optional filters applied."""
        query = select(self._model)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]

        if materia_id is not None:
            query = query.where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        if cohorte_id is not None:
            query = query.where(self._model.cohorte_id == cohorte_id)  # type: ignore[union-attr]
        if tipo is not None:
            query = query.where(self._model.tipo == tipo)  # type: ignore[union-attr]

        query = query.order_by(self._model.created_at.desc())  # type: ignore[union-attr]
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_evaluaciones_activas(self) -> int:
        """Return count of active (non-deleted) evaluaciones in the tenant."""
        query = select(func.count(self._model.id))  # type: ignore[arg-type]
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.scalar_one()


__all__ = ["EvaluacionRepository"]

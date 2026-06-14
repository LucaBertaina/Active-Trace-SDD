"""ResultadoEvaluacionRepository — tenant-scoped CRUD for ResultadoEvaluacion.

Extends ``BaseRepository[ResultadoEvaluacion]`` with methods for upsert
(update if exists, create if not), and fetching results by evaluacion.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.resultado_evaluacion import ResultadoEvaluacion
from app.repositories.base import BaseRepository


class ResultadoEvaluacionRepository(BaseRepository[ResultadoEvaluacion]):
    """Repository for ``ResultadoEvaluacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[ResultadoEvaluacion]:
        return ResultadoEvaluacion

    async def upsert(
        self,
        evaluacion_id: uuid.UUID,
        alumno_id: uuid.UUID,
        nota_final: str,
    ) -> ResultadoEvaluacion:
        """Create or update a result for a student in an evaluation.

        If a result already exists for (evaluacion_id, alumno_id), update
        the nota_final. Otherwise, create a new record.

        Returns the result (created or updated).
        """
        existing = await self.get_by_evaluacion_y_alumno(evaluacion_id, alumno_id)
        if existing is not None:
            existing.nota_final = nota_final  # type: ignore[union-attr]
            return await self.update(existing)

        from app.models.resultado_evaluacion import ResultadoEvaluacion

        entity = ResultadoEvaluacion(
            tenant_id=self._tenant_id,
            evaluacion_id=evaluacion_id,
            alumno_id=alumno_id,
            nota_final=nota_final,
        )
        return await self.create(entity)

    async def get_by_evaluacion_y_alumno(
        self,
        evaluacion_id: uuid.UUID,
        alumno_id: uuid.UUID,
    ) -> ResultadoEvaluacion | None:
        """Return a single result for (evaluacion_id, alumno_id)."""
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
            self._model.alumno_id == alumno_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_by_evaluacion(
        self,
        evaluacion_id: uuid.UUID,
    ) -> list[ResultadoEvaluacion]:
        """Return all results for a given evaluacion."""
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        query = query.order_by(self._model.created_at.asc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_resultados(self) -> int:
        """Return count of all resultados in the tenant."""
        from sqlalchemy import func

        query = select(func.count(self._model.id))  # type: ignore[arg-type]
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.scalar_one()


__all__ = ["ResultadoEvaluacionRepository"]

"""TurnoEvaluacionRepository — tenant-scoped CRUD for TurnoEvaluacion.

Extends ``BaseRepository[TurnoEvaluacion]`` with methods for fetching
turnos by evaluacion, bulk creation, and pessimistic locking (SELECT FOR
UPDATE) for cupo verification.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models.turno_evaluacion import TurnoEvaluacion
from app.repositories.base import BaseRepository


class TurnoEvaluacionRepository(BaseRepository[TurnoEvaluacion]):
    """Repository for ``TurnoEvaluacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[TurnoEvaluacion]:
        return TurnoEvaluacion

    async def get_by_evaluacion(
        self,
        evaluacion_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[TurnoEvaluacion]:
        """Return all turnos for a given evaluacion, ordered by fecha_hora."""
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        query = query.order_by(self._model.fecha_hora.asc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_with_lock(self, turno_id: uuid.UUID) -> TurnoEvaluacion | None:
        """Retrieve a turno with FOR UPDATE lock for cupo verification.

        Must be called within an active transaction. Locks the row until
        the transaction is committed or rolled back.
        """
        query = (
            select(self._model)
            .where(self._model.id == turno_id)  # type: ignore[union-attr]
            .with_for_update()
        )
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def bulk_create(
        self,
        turnos: list[TurnoEvaluacion],
    ) -> list[TurnoEvaluacion]:
        """Insert multiple turnos and return them with generated fields."""
        if not turnos:
            return []

        data = []
        for t in turnos:
            data.append({
                "id": t.id,
                "tenant_id": t.tenant_id,
                "evaluacion_id": t.evaluacion_id,
                "fecha_hora": t.fecha_hora,
                "cupo_maximo": t.cupo_maximo,
            })

        stmt = pg_insert(TurnoEvaluacion).values(data)
        stmt = stmt.returning(TurnoEvaluacion)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())


__all__ = ["TurnoEvaluacionRepository"]

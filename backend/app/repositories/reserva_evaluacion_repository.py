"""ReservaEvaluacionRepository — tenant-scoped CRUD for ReservaEvaluacion.

Extends ``BaseRepository[ReservaEvaluacion]`` with methods for checking
existing reservations, counting active reservations per turno, and
cancellation (update state).
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.enums import EstadoReserva
from app.models.reserva_evaluacion import ReservaEvaluacion
from app.repositories.base import BaseRepository


class ReservaEvaluacionRepository(BaseRepository[ReservaEvaluacion]):
    """Repository for ``ReservaEvaluacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[ReservaEvaluacion]:
        return ReservaEvaluacion

    async def get_by_alumno_y_evaluacion(
        self,
        alumno_id: uuid.UUID,
        evaluacion_id: uuid.UUID,
        *,
        solo_activa: bool = True,
    ) -> list[ReservaEvaluacion]:
        """Return reservations for a student in a given evaluacion.

        Args:
            alumno_id: The student's user ID.
            evaluacion_id: The evaluation ID.
            solo_activa: If True, only return active reservations.
        """
        from app.models.turno_evaluacion import TurnoEvaluacion

        query = (
            select(self._model)
            .join(TurnoEvaluacion, self._model.turno_id == TurnoEvaluacion.id)  # type: ignore[union-attr]
            .where(
                self._model.alumno_id == alumno_id,  # type: ignore[union-attr]
                TurnoEvaluacion.evaluacion_id == evaluacion_id,
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
        )
        query = self._apply_tenant_scope(query)
        if solo_activa:
            query = query.where(self._model.estado == EstadoReserva.ACTIVA)  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_activa_by_turno_y_alumno(
        self,
        turno_id: uuid.UUID,
        alumno_id: uuid.UUID,
    ) -> ReservaEvaluacion | None:
        """Return an active reservation for a specific turno+alumno combo."""
        query = select(self._model).where(
            self._model.turno_id == turno_id,  # type: ignore[union-attr]
            self._model.alumno_id == alumno_id,  # type: ignore[union-attr]
            self._model.estado == EstadoReserva.ACTIVA,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def count_activas_by_turno(self, turno_id: uuid.UUID) -> int:
        """Count active reservations for a given turno."""
        query = select(func.count(self._model.id)).where(  # type: ignore[arg-type]
            self._model.turno_id == turno_id,  # type: ignore[union-attr]
            self._model.estado == EstadoReserva.ACTIVA,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.scalar_one()

    async def cancel(self, reserva_id: uuid.UUID) -> ReservaEvaluacion | None:
        """Cancel a reservation by setting its state to Cancelada.

        Returns the updated reserva or None if not found.
        """
        entity = await self.get(reserva_id)
        if entity is None:
            return None

        entity.estado = EstadoReserva.CANCELADA  # type: ignore[union-attr]
        return await self.update(entity)

    async def get_many_con_detalle(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        estado: EstadoReserva | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ReservaEvaluacion]:
        """Return reservations with joins to Evaluacion and TurnoEvaluacion.

        Supports optional filtering by materia, date range, and estado.
        """
        from app.models.evaluacion import Evaluacion
        from app.models.turno_evaluacion import TurnoEvaluacion

        query = (
            select(self._model)
            .join(TurnoEvaluacion, self._model.turno_id == TurnoEvaluacion.id)  # type: ignore[union-attr]
            .join(Evaluacion, TurnoEvaluacion.evaluacion_id == Evaluacion.id)
        )
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]

        if materia_id is not None:
            query = query.where(Evaluacion.materia_id == materia_id)
        if fecha_desde is not None:
            query = query.where(TurnoEvaluacion.fecha_hora >= fecha_desde)
        if fecha_hasta is not None:
            query = query.where(TurnoEvaluacion.fecha_hora <= fecha_hasta)
        if estado is not None:
            query = query.where(self._model.estado == estado)  # type: ignore[union-attr]
        elif estado is None:
            # Default: only active
            query = query.where(self._model.estado == EstadoReserva.ACTIVA)  # type: ignore[union-attr]

        query = query.order_by(TurnoEvaluacion.fecha_hora.asc())
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_reservas_activas(self) -> int:
        """Return count of active reservations in the tenant."""
        query = select(func.count(self._model.id))  # type: ignore[arg-type]
        query = self._apply_tenant_scope(query)
        query = query.where(
            self._model.estado == EstadoReserva.ACTIVA,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        result = await self.session.execute(query)
        return result.scalar_one()

    async def get_by_turno(
        self,
        turno_id: uuid.UUID,
        *,
        solo_activas: bool = True,
    ) -> list[ReservaEvaluacion]:
        """Return reservations for a given turno."""
        query = select(self._model).where(
            self._model.turno_id == turno_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if solo_activas:
            query = query.where(self._model.estado == EstadoReserva.ACTIVA)  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = ["ReservaEvaluacionRepository"]

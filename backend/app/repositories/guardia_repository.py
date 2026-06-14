"""GuardiaRepository — tenant-scoped CRUD for Guardia entities.

Extends ``BaseRepository[Guardia]`` with domain-specific query
methods for filtering guardias by materia, asignacion, carrera,
cohorte, dia, estado, and date ranges.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select

from app.models.enums import DiaSemana, EstadoGuardia
from app.models.guardia import Guardia
from app.repositories.base import BaseRepository


class GuardiaRepository(BaseRepository[Guardia]):
    """Repository for ``Guardia`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Guardia]:
        return Guardia

    async def get_many_filtered(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        asignacion_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        dia: DiaSemana | None = None,
        estado: EstadoGuardia | None = None,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Guardia]:
        """Return guardias with optional filters applied.

        All filter parameters are optional and AND-combined.
        Date filters apply to ``created_at`` (registration date).
        """
        query = select(self._model)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]

        if materia_id is not None:
            query = query.where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        if asignacion_id is not None:
            query = query.where(self._model.asignacion_id == asignacion_id)  # type: ignore[union-attr]
        if carrera_id is not None:
            query = query.where(self._model.carrera_id == carrera_id)  # type: ignore[union-attr]
        if cohorte_id is not None:
            query = query.where(self._model.cohorte_id == cohorte_id)  # type: ignore[union-attr]
        if dia is not None:
            query = query.where(self._model.dia == dia)  # type: ignore[union-attr]
        if estado is not None:
            query = query.where(self._model.estado == estado)  # type: ignore[union-attr]
        if fecha_desde is not None:
            query = query.where(self._model.created_at >= fecha_desde)  # type: ignore[union-attr]
        if fecha_hasta is not None:
            query = query.where(self._model.created_at <= fecha_hasta)  # type: ignore[union-attr]

        query = query.order_by(self._model.created_at.desc())  # type: ignore[union-attr]
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def update_estado(
        self,
        guardia_id: uuid.UUID,
        estado: EstadoGuardia,
    ) -> Guardia | None:
        """Update the state of a guardia.

        Returns the updated guardia or ``None`` if not found.
        """
        entity = await self.get(guardia_id)
        if entity is None:
            return None

        entity.estado = estado  # type: ignore[union-attr]
        return await self.update(entity)


__all__ = ["GuardiaRepository"]

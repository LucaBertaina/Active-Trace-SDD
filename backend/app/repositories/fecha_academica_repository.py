"""FechaAcademicaRepository — tenant-scoped CRUD for FechaAcademica.

Extends ``BaseRepository[FechaAcademica]`` with filtering methods for
materia, cohorte, tipo, and periodo.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.enums import TipoEvaluacion
from app.models.fecha_academica import FechaAcademica
from app.repositories.base import BaseRepository


class FechaAcademicaRepository(BaseRepository[FechaAcademica]):
    """Repository for ``FechaAcademica`` entities with tenant isolation."""

    @property
    def _model(self) -> type[FechaAcademica]:
        return FechaAcademica

    async def get_many_filtered(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        tipo: TipoEvaluacion | None = None,
        periodo: str | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FechaAcademica]:
        """Return fechas academicas with optional filters, ordered by fecha."""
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
        if periodo is not None:
            query = query.where(self._model.periodo == periodo)  # type: ignore[union-attr]

        query = query.order_by(self._model.fecha.asc())  # type: ignore[union-attr]
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def update_fecha(
        self,
        fecha_id: uuid.UUID,
        *,
        fecha: str | None = None,
        titulo: str | None = None,
        tipo: TipoEvaluacion | None = None,
        numero: int | None = None,
        periodo: str | None = None,
    ) -> FechaAcademica | None:
        """Update specific fields of a fecha academica.

        Returns the updated entity or None if not found.
        """
        entity = await self.get(fecha_id)
        if entity is None:
            return None

        if fecha is not None:
            from datetime import date
            entity.fecha = date.fromisoformat(fecha) if isinstance(fecha, str) else fecha  # type: ignore[union-attr]
        if titulo is not None:
            entity.titulo = titulo  # type: ignore[union-attr]
        if tipo is not None:
            entity.tipo = tipo  # type: ignore[union-attr]
        if numero is not None:
            entity.numero = numero  # type: ignore[union-attr]
        if periodo is not None:
            entity.periodo = periodo  # type: ignore[union-attr]

        return await self.update(entity)


__all__ = ["FechaAcademicaRepository"]

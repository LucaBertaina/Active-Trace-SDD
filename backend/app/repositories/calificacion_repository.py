"""CalificacionRepository — tenant-scoped CRUD for grade records.

Extends ``BaseRepository[Calificacion]`` with materia/entrada scoped queries
and bulk insert support.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.calificacion import Calificacion
from app.repositories.base import BaseRepository


class CalificacionRepository(BaseRepository[Calificacion]):
    """Repository for ``Calificacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Calificacion]:
        return Calificacion

    async def get_by_materia(
        self,
        materia_id: uuid.UUID,
        *,
        actividad_nombre: str | None = None,
        include_deleted: bool = False,
    ) -> list[Calificacion]:
        """List calificaciones for a materia, with optional activity filter."""
        query = select(self._model).where(
            self._model.materia_id == materia_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        if actividad_nombre:
            query = query.where(
                self._model.actividad_nombre == actividad_nombre  # type: ignore[union-attr]
            )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_by_entrada_padron(
        self,
        entrada_padron_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[Calificacion]:
        """List calificaciones for a specific student entry."""
        query = select(self._model).where(
            self._model.entrada_padron_id == entrada_padron_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_actividades_nombres(
        self,
        materia_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[str]:
        """Return distinct ``actividad_nombre`` values for a materia.

        Args:
            materia_id: The subject UUID.
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            List of unique activity name strings.
        """
        from sqlalchemy import func

        query = (
            select(func.distinct(self._model.actividad_nombre))  # type: ignore[union-attr]
            .where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return [row[0] for row in result.all()]

    async def get_by_materia_y_cohorte(
        self,
        materia_id: uuid.UUID,
        cohorte_id: uuid.UUID | None = None,
        *,
        include_deleted: bool = False,
    ) -> list[Calificacion]:
        """Return all calificaciones for a materia, optionally filtered by cohorte."""
        query = select(self._model).where(
            self._model.materia_id == materia_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        if cohorte_id is not None:
            query = query.where(self._model.cohorte_id == cohorte_id)  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def bulk_create(self, entries: list[Calificacion]) -> list[Calificacion]:
        """Insert multiple calificaciones in a single flush.

        Args:
            entries: List of unsaved ``Calificacion`` instances.

        Returns:
            The list of persisted entries with generated fields populated.
        """
        self.session.add_all(entries)
        await self.session.flush()
        for entry in entries:
            await self.session.refresh(entry)
        return entries


__all__ = [
    "CalificacionRepository",
]

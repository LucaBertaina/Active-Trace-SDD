"""TareaRepository and ComentarioTareaRepository — tenant-scoped CRUD.

``TareaRepository`` extends ``BaseRepository[Tarea]`` with filtering support
(estado, materia_id, asignado_a, asignado_por, free-text search via ILIKE).

``ComentarioTareaRepository`` provides create and list-by-tarea operations.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoTarea
from app.models.tarea import ComentarioTarea, Tarea
from app.repositories.base import BaseRepository


class TareaRepository(BaseRepository[Tarea]):
    """Repository for ``Tarea`` entities with tenant-scoped CRUD and filtering."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id)

    @property
    def _model(self) -> type[Tarea]:
        return Tarea

    async def listar(
        self,
        *,
        asignado_a: uuid.UUID | None = None,
        asignado_por: uuid.UUID | None = None,
        materia_id: uuid.UUID | None = None,
        estado: EstadoTarea | None = None,
        q: str | None = None,
    ) -> list[Tarea]:
        """List tareas with optional filters.

        All filters are AND-combined. Results are tenant-scoped and exclude
        soft-deleted records.

        Args:
            asignado_a: Filter by assigned user.
            asignado_por: Filter by assigning user.
            materia_id: Filter by materia.
            estado: Filter by state.
            q: Free-text search on ``descripcion`` using ILIKE.

        Returns:
            List of matching ``Tarea`` instances.
        """
        query = select(self._model)
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]

        if asignado_a is not None:
            query = query.where(self._model.asignado_a == asignado_a)  # type: ignore[union-attr]
        if asignado_por is not None:
            query = query.where(self._model.asignado_por == asignado_por)  # type: ignore[union-attr]
        if materia_id is not None:
            query = query.where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        if estado is not None:
            query = query.where(self._model.estado == estado)  # type: ignore[union-attr]
        if q is not None and q.strip():
            query = query.where(
                self._model.descripcion.ilike(f"%{q}%")  # type: ignore[union-attr]
            )

        query = query.order_by(self._model.created_at.desc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


class ComentarioTareaRepository(BaseRepository[ComentarioTarea]):
    """Repository for ``ComentarioTarea`` entities."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id)

    @property
    def _model(self) -> type[ComentarioTarea]:
        return ComentarioTarea

    async def create(self, entity: ComentarioTarea) -> ComentarioTarea:
        """Persist a new comment."""
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def listar_por_tarea(self, tarea_id: uuid.UUID) -> list[ComentarioTarea]:
        """List non-deleted comments for a tarea, ordered by created_at ASC.

        Args:
            tarea_id: UUID of the parent tarea.

        Returns:
            List of ``ComentarioTarea`` instances in chronological order.
        """
        query = (
            select(self._model)
            .where(
                self._model.tarea_id == tarea_id,  # type: ignore[union-attr]
                self._model.deleted_at.is_(None),  # type: ignore[union-attr]
            )
            .order_by(self._model.created_at.asc())  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

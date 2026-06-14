"""InstanciaEncuentroRepository — tenant-scoped CRUD for InstanciaEncuentro.

Extends ``BaseRepository[InstanciaEncuentro]`` with domain-specific
query methods for finding instances by materia, slot, and bulk operations.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.enums import EstadoEncuentro
from app.models.instancia_encuentro import InstanciaEncuentro
from app.repositories.base import BaseRepository


class InstanciaEncuentroRepository(BaseRepository[InstanciaEncuentro]):
    """Repository for ``InstanciaEncuentro`` entities with tenant isolation."""

    @property
    def _model(self) -> type[InstanciaEncuentro]:
        return InstanciaEncuentro

    async def get_by_materia(
        self,
        materia_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[InstanciaEncuentro]:
        """Return all instances for a given materia, ordered by fecha."""
        query = select(self._model).where(self._model.materia_id == materia_id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        query = query.order_by(self._model.fecha.asc(), self._model.hora.asc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_by_slot(
        self,
        slot_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[InstanciaEncuentro]:
        """Return all instances belonging to a given slot, ordered by fecha."""
        query = select(self._model).where(self._model.slot_id == slot_id)  # type: ignore[union-attr]
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        query = query.order_by(self._model.fecha.asc(), self._model.hora.asc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def update_instancia(
        self,
        instancia_id: uuid.UUID,
        *,
        estado: EstadoEncuentro | None = None,
        meet_url: str | None = None,
        video_url: str | None = None,
        comentario: str | None = None,
    ) -> InstanciaEncuentro | None:
        """Update specific fields of an instance.

        Returns the updated instance or ``None`` if not found.
        Only the provided fields are updated.
        """
        entity = await self.get(instancia_id)
        if entity is None:
            return None

        if estado is not None:
            entity.estado = estado  # type: ignore[union-attr]
        if meet_url is not None:
            entity.meet_url = meet_url  # type: ignore[union-attr]
        if video_url is not None:
            entity.video_url = video_url  # type: ignore[union-attr]
        if comentario is not None:
            entity.comentario = comentario  # type: ignore[union-attr]

        return await self.update(entity)

    async def bulk_get_by_ids(
        self,
        ids: list[uuid.UUID],
    ) -> list[InstanciaEncuentro]:
        """Return all instances matching the given list of IDs.

        Used for loading all instances generated for a slot.
        """
        query = select(self._model).where(
            self._model.id.in_(ids),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        query = query.order_by(self._model.fecha.asc(), self._model.hora.asc())  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = ["InstanciaEncuentroRepository"]

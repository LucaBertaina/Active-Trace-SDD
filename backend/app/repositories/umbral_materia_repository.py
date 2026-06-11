"""UmbralMateriaRepository — tenant-scoped CRUD for pass threshold config.

Extends ``BaseRepository[UmbralMateria]`` with asignacion-scoped queries
and upsert support.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select

from app.models.umbral_materia import UmbralMateria
from app.repositories.base import BaseRepository


class UmbralMateriaRepository(BaseRepository[UmbralMateria]):
    """Repository for ``UmbralMateria`` entities with tenant isolation."""

    @property
    def _model(self) -> type[UmbralMateria]:
        return UmbralMateria

    async def get_by_asignacion(
        self,
        asignacion_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> UmbralMateria | None:
        """Get the umbral config for a specific teaching assignment.

        Returns ``None`` if not configured.
        """
        query = select(self._model).where(
            self._model.asignacion_id == asignacion_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def upsert(
        self,
        *,
        asignacion_id: uuid.UUID,
        umbral_pct: int,
        valores_aprobatorios: list[str],
        updated_by_id: uuid.UUID,
    ) -> UmbralMateria:
        """Create a new UmbralMateria or update an existing one.

        Args:
            asignacion_id: The teaching assignment.
            umbral_pct: Numeric percentage threshold.
            valores_aprobatorios: List of passing textual values.
            updated_by_id: User making the change.

        Returns:
            The created or updated ``UmbralMateria``.
        """
        existing = await self.get_by_asignacion(asignacion_id)
        if existing:
            existing.umbral_pct = umbral_pct
            existing.valores_aprobatorios = valores_aprobatorios
            existing.updated_by_id = updated_by_id
            await self.session.flush()
            await self.session.refresh(existing)
            return existing

        entity = UmbralMateria(
            tenant_id=self._tenant_id,  # type: ignore[arg-type]
            asignacion_id=asignacion_id,
            umbral_pct=umbral_pct,
            valores_aprobatorios=valores_aprobatorios,
            updated_by_id=updated_by_id,
        )
        return await self.create(entity)


__all__ = [
    "UmbralMateriaRepository",
]

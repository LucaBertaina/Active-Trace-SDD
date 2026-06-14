"""PadronColoquioRepository — tenant-scoped CRUD for PadronColoquio.

Extends ``BaseRepository[PadronColoquio]`` with methods for bulk import
(ignoring duplicates), checking if a student is convened, and counting
convened students per evaluation.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models.padron_coloquio import PadronColoquio
from app.repositories.base import BaseRepository


class PadronColoquioRepository(BaseRepository[PadronColoquio]):
    """Repository for ``PadronColoquio`` entities with tenant isolation."""

    @property
    def _model(self) -> type[PadronColoquio]:
        return PadronColoquio

    async def bulk_create(
        self,
        entries: list[PadronColoquio],
    ) -> list[PadronColoquio]:
        """Insert multiple padron entries, ignoring duplicates.

        Uses PostgreSQL INSERT … ON CONFLICT DO NOTHING to skip entries
        that already exist (unique constraint on evaluacion_id + alumno_id).
        """
        if not entries:
            return []

        data = []
        for e in entries:
            data.append({
                "id": e.id,
                "tenant_id": e.tenant_id,
                "evaluacion_id": e.evaluacion_id,
                "alumno_id": e.alumno_id,
            })

        stmt = pg_insert(PadronColoquio).values(data)
        stmt = stmt.on_conflict_do_nothing(
            constraint="uq_padron_coloquio_evaluacion_alumno",
        )
        stmt = stmt.returning(PadronColoquio)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def get_by_evaluacion(
        self,
        evaluacion_id: uuid.UUID,
        *,
        include_deleted: bool = False,
    ) -> list[PadronColoquio]:
        """Return all padron entries for a given evaluacion."""
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def exists(
        self,
        evaluacion_id: uuid.UUID,
        alumno_id: uuid.UUID,
    ) -> bool:
        """Check if a student is convened to an evaluation."""
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
            self._model.alumno_id == alumno_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none() is not None

    async def count_by_evaluacion(self, evaluacion_id: uuid.UUID) -> int:
        """Count convened (non-deleted) students in an evaluacion."""
        query = select(func.count(self._model.id)).where(  # type: ignore[arg-type]
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.scalar_one()

    async def delete_convocado(
        self,
        evaluacion_id: uuid.UUID,
        alumno_id: uuid.UUID,
    ) -> bool:
        """Soft-delete a convened student from an evaluacion.

        Returns True if a record was found and deleted, False otherwise.
        """
        query = select(self._model).where(
            self._model.evaluacion_id == evaluacion_id,  # type: ignore[union-attr]
            self._model.alumno_id == alumno_id,  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        entity = result.unique().scalar_one_or_none()
        if entity is None:
            return False

        entity.deleted_at = func.now()  # type: ignore[union-attr]
        await self.session.flush()
        return True

    async def count_alumnos_activos(self) -> int:
        """Return count of distinct active (non-deleted) alumnos in padron."""
        query = select(func.count(func.distinct(self._model.alumno_id)))  # type: ignore[arg-type]
        query = self._apply_tenant_scope(query)
        query = query.where(self._model.deleted_at.is_(None))  # type: ignore[union-attr]
        result = await self.session.execute(query)
        return result.scalar_one()


__all__ = ["PadronColoquioRepository"]

"""LiquidacionRepository — tenant-scoped CRUD for settlement entities.

Provides methods for querying by cohorte+periodo and filtered listing
with KPI aggregation support.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.models.enums import EstadoLiquidacion
from app.models.liquidacion import Liquidacion
from app.repositories.base import BaseRepository


class LiquidacionRepository(BaseRepository[Liquidacion]):
    """Repository for ``Liquidacion`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Liquidacion]:
        return Liquidacion

    async def get_by_cohorte_periodo(
        self,
        cohorte_id: uuid.UUID,
        periodo: str,
        *,
        include_deleted: bool = False,
    ) -> list[Liquidacion]:
        """Return all liquidaciones for a cohorte+periodo combination.

        Args:
            cohorte_id: The cohort UUID.
            periodo: Period string (e.g. ``"2026-06"``).
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            List of matching ``Liquidacion`` instances.
        """
        query = (
            select(Liquidacion)
            .where(
                Liquidacion.cohorte_id == cohorte_id,
                Liquidacion.periodo == periodo,
            )
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(Liquidacion.deleted_at.is_(None))
        query = query.order_by(Liquidacion.created_at.desc())
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def find_by_filters(
        self,
        *,
        cohorte_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoLiquidacion | None = None,
        usuario_id: uuid.UUID | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Liquidacion]:
        """Retrieve liquidaciones with optional filtering and pagination.

        Args:
            cohorte_id: Filter by cohort.
            periodo: Filter by period (YYYY-MM).
            estado: Filter by estado (ABIERTA / CERRADA).
            usuario_id: Filter by docente.
            include_deleted: If ``True``, include soft-deleted records.
            limit: Maximum number of records to return.
            offset: Number of records to skip.

        Returns:
            List of matching ``Liquidacion`` instances.
        """
        query = select(Liquidacion)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(Liquidacion.deleted_at.is_(None))
        if cohorte_id is not None:
            query = query.where(Liquidacion.cohorte_id == cohorte_id)
        if periodo is not None:
            query = query.where(Liquidacion.periodo == periodo)
        if estado is not None:
            query = query.where(Liquidacion.estado == estado)
        if usuario_id is not None:
            query = query.where(Liquidacion.usuario_id == usuario_id)
        query = query.limit(limit).offset(offset)
        query = query.order_by(Liquidacion.created_at.desc())
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_by_filters(
        self,
        *,
        cohorte_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoLiquidacion | None = None,
        usuario_id: uuid.UUID | None = None,
    ) -> int:
        """Count liquidaciones matching the given filters.

        Args:
            Same as ``find_by_filters`` minus pagination.

        Returns:
            Total count of matching records.
        """
        query = select(func.count(Liquidacion.id))
        query = self._apply_tenant_scope(query)
        query = query.where(Liquidacion.deleted_at.is_(None))
        if cohorte_id is not None:
            query = query.where(Liquidacion.cohorte_id == cohorte_id)
        if periodo is not None:
            query = query.where(Liquidacion.periodo == periodo)
        if estado is not None:
            query = query.where(Liquidacion.estado == estado)
        if usuario_id is not None:
            query = query.where(Liquidacion.usuario_id == usuario_id)
        result = await self.session.execute(query)
        return result.scalar() or 0


__all__ = [
    "LiquidacionRepository",
]

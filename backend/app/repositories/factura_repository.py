"""FacturaRepository — tenant-scoped CRUD for invoice entities.

Provides filtered listing and estado update methods.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from app.models.enums import EstadoFactura
from app.models.factura import Factura
from app.repositories.base import BaseRepository


class FacturaRepository(BaseRepository[Factura]):
    """Repository for ``Factura`` entities with tenant isolation."""

    @property
    def _model(self) -> type[Factura]:
        return Factura

    async def find_by_filters(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoFactura | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Factura]:
        """Retrieve facturas with optional filtering and pagination.

        Args:
            usuario_id: Filter by docente.
            periodo: Filter by period (YYYY-MM).
            estado: Filter by estado (PENDIENTE / ABONADA).
            include_deleted: If ``True``, include soft-deleted records.
            limit: Maximum number of records to return.
            offset: Number of records to skip.

        Returns:
            List of matching ``Factura`` instances.
        """
        query = select(Factura)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(Factura.deleted_at.is_(None))
        if usuario_id is not None:
            query = query.where(Factura.usuario_id == usuario_id)
        if periodo is not None:
            query = query.where(Factura.periodo == periodo)
        if estado is not None:
            query = query.where(Factura.estado == estado)
        query = query.order_by(Factura.cargada_at.desc())
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def count_by_filters(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoFactura | None = None,
    ) -> int:
        """Count facturas matching the given filters.

        Args:
            Same as ``find_by_filters`` minus pagination.

        Returns:
            Total count of matching records.
        """
        query = select(func.count(Factura.id))
        query = self._apply_tenant_scope(query)
        query = query.where(Factura.deleted_at.is_(None))
        if usuario_id is not None:
            query = query.where(Factura.usuario_id == usuario_id)
        if periodo is not None:
            query = query.where(Factura.periodo == periodo)
        if estado is not None:
            query = query.where(Factura.estado == estado)
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def update_estado(
        self,
        factura_id: uuid.UUID,
        nuevo_estado: EstadoFactura,
    ) -> Factura | None:
        """Update the estado of a factura and set timestamp accordingly.

        When transitioning to ``ABONADA``, sets ``abonada_at``.
        The service layer must enforce:
        - Only ``PENDIENTE`` → ``ABONADA`` (no reverse).
        - Only for facturante users.

        Args:
            factura_id: UUID of the factura to update.
            nuevo_estado: New estado value.

        Returns:
            The updated ``Factura`` or ``None`` if not found.
        """
        factura = await self.get(factura_id)
        if factura is None:
            return None

        factura.estado = nuevo_estado
        if nuevo_estado == EstadoFactura.ABONADA:
            factura.abonada_at = datetime.now(timezone.utc)

        return await self.update(factura)


__all__ = [
    "FacturaRepository",
]

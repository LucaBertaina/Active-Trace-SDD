"""SalarioPlusRepository — tenant-scoped CRUD for plus salary entities.

Provides ``get_vigentes_by_grupo_y_rol()`` to find active plus records
for a group+role combination at a specific point in time.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select

from app.models.salario_plus import SalarioPlus
from app.repositories.base import BaseRepository


class SalarioPlusRepository(BaseRepository[SalarioPlus]):
    """Repository for ``SalarioPlus`` entities with tenant isolation."""

    @property
    def _model(self) -> type[SalarioPlus]:
        return SalarioPlus

    async def get_vigentes_by_grupo_y_rol(
        self,
        grupo: str,
        rol: str,
        periodo: date,
        *,
        include_deleted: bool = False,
    ) -> list[SalarioPlus]:
        """Find all active plus records for *grupo* + *rol* valid on *periodo*.

        A record is "vigente" when:
        - ``desde <= periodo`` AND (``hasta IS NULL`` OR ``hasta >= periodo``)
        - Not soft-deleted (unless ``include_deleted=True``)
        - Scoped to the repository's tenant.

        Args:
            grupo: Plus group key (e.g. ``"LABORATORIO"``).
            rol: Role name (e.g. ``"PROFESOR"``).
            periodo: Reference date (typically the last day of the month).
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            List of matching ``SalarioPlus`` instances.
        """
        query = (
            select(SalarioPlus)
            .where(
                SalarioPlus.grupo == grupo,
                SalarioPlus.rol == rol,
                SalarioPlus.desde <= periodo,
                (SalarioPlus.hasta.is_(None)) | (SalarioPlus.hasta >= periodo),
            )
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(SalarioPlus.deleted_at.is_(None))
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_vigentes_by_rol(
        self,
        rol: str,
        periodo: date,
        *,
        include_deleted: bool = False,
    ) -> list[SalarioPlus]:
        """Find all active plus records for *rol* valid on *periodo*.

        Useful for bulk-loading all plus records for a given role across
        all groups in a single query.

        Args:
            rol: Role name (e.g. ``"PROFESOR"``).
            periodo: Reference date (typically the last day of the month).
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            List of matching ``SalarioPlus`` instances.
        """
        query = (
            select(SalarioPlus)
            .where(
                SalarioPlus.rol == rol,
                SalarioPlus.desde <= periodo,
                (SalarioPlus.hasta.is_(None)) | (SalarioPlus.hasta >= periodo),
            )
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(SalarioPlus.deleted_at.is_(None))
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())


__all__ = [
    "SalarioPlusRepository",
]

"""SalarioBaseRepository — tenant-scoped CRUD for base salary entities.

Provides ``get_vigente()`` to find the active base salary for a given role
at a specific point in time (period end date).
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select

from app.models.salario_base import SalarioBase
from app.repositories.base import BaseRepository


class SalarioBaseRepository(BaseRepository[SalarioBase]):
    """Repository for ``SalarioBase`` entities with tenant isolation."""

    @property
    def _model(self) -> type[SalarioBase]:
        return SalarioBase

    async def get_vigente(
        self,
        rol: str,
        periodo: date,
        *,
        include_deleted: bool = False,
    ) -> SalarioBase | None:
        """Find the active base salary for *rol* valid on *periodo*.

        A record is "vigente" when:
        - ``desde <= periodo`` AND (``hasta IS NULL`` OR ``hasta >= periodo``)
        - Not soft-deleted (unless ``include_deleted=True``)
        - Scoped to the repository's tenant.

        Args:
            rol: Role name (e.g. ``"PROFESOR"``).
            periodo: Reference date (typically the last day of the month).
            include_deleted: If ``True``, include soft-deleted records.

        Returns:
            The matching ``SalarioBase`` or ``None``.
        """
        query = (
            select(SalarioBase)
            .where(
                SalarioBase.rol == rol,
                SalarioBase.desde <= periodo,
                (SalarioBase.hasta.is_(None)) | (SalarioBase.hasta >= periodo),
            )
        )
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(SalarioBase.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()


__all__ = [
    "SalarioBaseRepository",
]

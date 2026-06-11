"""UmbralService — business logic for pass-threshold configuration.

Manages ``UmbralMateria`` records per teaching assignment, providing
a default fallback when no explicit configuration exists.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calificacion import (
    DEFAULT_UMBRAL_PCT,
    DEFAULT_VALORES_APROBATORIOS,
)
from app.models.umbral_materia import UmbralMateria
from app.repositories.umbral_materia_repository import UmbralMateriaRepository


class UmbralService:
    """Business logic for umbral (pass-threshold) operations.

    Args:
        session: Active SQLAlchemy async session.
        tenant_id: Tenant scope UUID.
        current_user_id: UUID of the authenticated user.
    """

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        current_user_id: uuid.UUID,
    ) -> None:
        self._repo = UmbralMateriaRepository(session, tenant_id=tenant_id)
        self._session = session
        self._tenant_id = tenant_id
        self._current_user_id = current_user_id

    async def obtener_o_crear_default(
        self,
        asignacion_id: uuid.UUID,
    ) -> UmbralMateria:
        """Retrieve the umbral for an assignment, or create one with defaults.

        If no ``UmbralMateria`` exists for the given ``asignacion_id``,
        a new one is created with ``umbral_pct=60`` and the standard set
        of passing textual values.

        Args:
            asignacion_id: The teaching assignment UUID.

        Returns:
            The existing or newly-created ``UmbralMateria``.
        """
        existing = await self._repo.get_by_asignacion(asignacion_id)
        if existing:
            return existing

        return await self._repo.upsert(
            asignacion_id=asignacion_id,
            umbral_pct=DEFAULT_UMBRAL_PCT,
            valores_aprobatorios=list(DEFAULT_VALORES_APROBATORIOS),
            updated_by_id=self._current_user_id,
        )

    async def actualizar(
        self,
        asignacion_id: uuid.UUID,
        umbral_pct: int | None = None,
        valores_aprobatorios: list[str] | None = None,
    ) -> UmbralMateria:
        """Create or update the umbral configuration for an assignment.

        Args:
            asignacion_id: The teaching assignment UUID.
            umbral_pct: Numeric percentage threshold.
            valores_aprobatorios: List of passing textual values.

        Returns:
            The created or updated ``UmbralMateria``.
        """
        pct = umbral_pct if umbral_pct is not None else DEFAULT_UMBRAL_PCT
        v = (
            valores_aprobatorios
            if valores_aprobatorios is not None
            else list(DEFAULT_VALORES_APROBATORIOS)
        )

        return await self._repo.upsert(
            asignacion_id=asignacion_id,
            umbral_pct=pct,
            valores_aprobatorios=v,
            updated_by_id=self._current_user_id,
        )


__all__ = ["UmbralService"]

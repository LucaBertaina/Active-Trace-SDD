"""CalificacionService — business logic for grade records.

Provides CRUD operations for individual ``Calificacion`` records,
including manual creation, listing with filters, soft-delete, and the
``calcular_aprobado`` helper that evaluates passing criteria against
a numeric threshold or list of accepted textual values.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calificacion import (
    DEFAULT_UMBRAL_PCT,
    DEFAULT_VALORES_APROBATORIOS,
    Calificacion,
    OrigenCalificacion,
)
from app.repositories.calificacion_repository import CalificacionRepository


class CalificacionService:
    """Business logic for calificacion operations.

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
        self._repo = CalificacionRepository(session, tenant_id=tenant_id)
        self._session = session
        self._tenant_id = tenant_id
        self._current_user_id = current_user_id

    # ── Helpers ─────────────────────────────────────────────────────────

    async def calcular_aprobado(
        self,
        nota: str,
        es_numerica: bool,
        umbral: int | None = None,
        valores_aprobatorios: list[str] | None = None,
    ) -> bool:
        """Evaluate whether a grade value meets the passing criteria.

        Args:
            nota: Raw grade string (e.g. ``"75"``, ``"Aprobado"``).
            es_numerica: ``True`` if the grade is numeric.
            umbral: Numeric threshold (default ``DEFAULT_UMBRAL_PCT`` = 60).
            valores_aprobatorios: Accepted textual pass values.

        Returns:
            ``True`` if the grade passes.
        """
        if es_numerica:
            threshold = umbral if umbral is not None else DEFAULT_UMBRAL_PCT
            try:
                nota_float = float(nota)
            except (ValueError, TypeError):
                return False
            return nota_float >= threshold
        else:
            valid = (
                valores_aprobatorios
                if valores_aprobatorios is not None
                else DEFAULT_VALORES_APROBATORIOS
            )
            return nota in valid

    # ── List ────────────────────────────────────────────────────────────

    async def listar(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        actividad_nombre: str | None = None,
        aprobado: bool | None = None,
    ) -> list[Calificacion]:
        """List calificaciones with optional filters.

        Args:
            materia_id: Required — filter by subject.
            carrera_id: Optional filter by career.
            cohorte_id: Optional filter by cohort.
            actividad_nombre: Optional filter by activity name.
            aprobado: Not implemented at service level (computed per-record).

        Returns:
            List of ``Calificacion`` ORM objects.
        """
        return await self._repo.get_by_materia(
            materia_id,
            actividad_nombre=actividad_nombre,
        )

    # ── Create manual ───────────────────────────────────────────────────

    async def crear_manual(
        self,
        entrada_padron_id: uuid.UUID,
        materia_id: uuid.UUID,
        actividad_nombre: str,
        nota: str,
        es_numerica: bool,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
    ) -> Calificacion:
        """Create a single manually-entered calificacion.

        Args:
            entrada_padron_id: FK to the student entry.
            materia_id: FK to the subject.
            actividad_nombre: Name of the evaluable activity.
            nota: Raw grade value.
            es_numerica: Whether the grade is numeric.
            carrera_id: Optional career context.
            cohorte_id: Optional cohort context.

        Returns:
            The persisted ``Calificacion`` instance.
        """
        calificacion = Calificacion(
            tenant_id=self._tenant_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            entrada_padron_id=entrada_padron_id,
            actividad_nombre=actividad_nombre.strip(),
            nota=nota.strip(),
            es_numerica=es_numerica,
            origen=OrigenCalificacion.MANUAL,
            cargado_por=self._current_user_id,
        )
        return await self._repo.create(calificacion)

    # ── Delete ──────────────────────────────────────────────────────────

    async def eliminar(self, calificacion_id: uuid.UUID) -> bool:
        """Soft-delete a calificacion by its UUID.

        Args:
            calificacion_id: UUID of the record to delete.

        Returns:
            ``True`` if the record was found and deleted,
            ``False`` if not found.
        """
        entity = await self._repo.get(calificacion_id)
        if entity is None:
            return False
        await self._repo.soft_delete(calificacion_id)
        return True


__all__ = ["CalificacionService"]

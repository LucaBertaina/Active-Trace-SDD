"""AsignacionService — business logic for assignment management.

An assignment links a user to a role within an academic context (materia,
carrera, cohorte, comisiones) with a validity period. The ``estado_vigencia``
field is computed dynamically, not stored.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asignacion import Asignacion
from app.repositories.asignacion_repository import AsignacionRepository


class AsignacionService:
    """Service for assignment CRUD with validity computation.

    Usage::

        service = AsignacionService(session, tenant_id=tenant.id)
        asignacion = await service.crear(data)
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._repo = AsignacionRepository(session, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ── Helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _calcular_vigencia(desde: date, hasta: date | None, ref: date | None = None) -> str:
        """Compute the validity status of an assignment.

        Returns ``"VIGENTE"`` if the assignment is currently valid,
        ``"VENCIDA"`` if it has expired.
        """
        today = ref or date.today()
        if desde <= today and (hasta is None or hasta >= today):
            return "VIGENTE"
        return "VENCIDA"

    @staticmethod
    def _set_vigencia(asignacion: Asignacion, ref: date | None = None) -> Asignacion:
        """Set ``estado_vigencia`` as a transient attribute on the instance."""
        asignacion.estado_vigencia = AsignacionService._calcular_vigencia(
            asignacion.desde, asignacion.hasta, ref,
        )
        return asignacion

    # ── CRUD ────────────────────────────────────────────────────────────

    async def listar(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        rol_id: uuid.UUID | None = None,
        vigente: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Asignacion]:
        """List assignments with optional filters.

        Each returned assignment includes a computed ``estado_vigencia``.
        """
        results = await self._repo.get_many_with_filters(
            usuario_id=usuario_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            rol_id=rol_id,
            vigente=vigente,
            limit=limit,
            offset=offset,
        )
        for a in results:
            self._set_vigencia(a)
        return results

    async def listar_por_usuario(self, usuario_id: uuid.UUID) -> list[Asignacion]:
        """List all assignments for a specific user with computed vigencia."""
        results = await self._repo.get_by_usuario(usuario_id)
        for a in results:
            self._set_vigencia(a)
        return results

    async def crear(
        self,
        usuario_id: uuid.UUID,
        rol_id: uuid.UUID,
        desde: date,
        *,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        comisiones: list[str] | None = None,
        responsable_id: uuid.UUID | None = None,
        hasta: date | None = None,
    ) -> Asignacion:
        """Create a new assignment.

        Args:
            usuario_id: The assigned user.
            rol_id: The role UUID.
            desde: Start date of validity.
            materia_id: Optional subject scope.
            carrera_id: Optional program scope.
            cohorte_id: Optional cohort scope.
            comisiones: Optional list of commission identifiers.
            responsable_id: Optional supervisor.
            hasta: Optional end date of validity.

        Returns:
            The created ``Asignacion``.
        """
        asignacion = Asignacion(
            tenant_id=self._tenant_id,
            usuario_id=usuario_id,
            rol_id=rol_id,
            desde=desde,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            comisiones=comisiones or [],
            responsable_id=responsable_id,
            hasta=hasta,
        )
        created = await self._repo.create(asignacion)
        self._set_vigencia(created)
        return created

    async def actualizar(self, asignacion_id: uuid.UUID, **kwargs: object) -> Asignacion | None:
        """Update an assignment's fields.

        Args:
            asignacion_id: The assignment UUID.
            **kwargs: Fields to update.

        Returns:
            The updated ``Asignacion``, or ``None`` if not found.
        """
        asignacion = await self._repo.get(asignacion_id)
        if asignacion is None:
            return None

        for key, value in kwargs.items():
            if hasattr(asignacion, key) and value is not None:
                setattr(asignacion, key, value)

        updated = await self._repo.update(asignacion)
        self._set_vigencia(updated)
        return updated

    async def eliminar(self, asignacion_id: uuid.UUID) -> bool:
        """Soft-delete an assignment.

        Returns:
            ``True`` if deleted, ``False`` if not found.
        """
        asignacion = await self._repo.get(asignacion_id, include_deleted=True)
        if asignacion is None or asignacion.deleted_at is not None:
            return False
        await self._repo.soft_delete(asignacion_id)
        return True


__all__ = ["AsignacionService"]

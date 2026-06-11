"""AsignacionRepository — tenant-scoped CRUD for assignment entities.

Provides methods for querying assignments by user, role, academic scope,
and validity period. All queries are tenant-scoped by default.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asignacion import Asignacion
from app.repositories.base import BaseRepository


class AsignacionRepository(BaseRepository[Asignacion]):
    """Tenant-scoped repository for the ``Asignacion`` entity."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id=tenant_id)

    @property
    def _model(self) -> type[Asignacion]:
        return Asignacion

    # ── Query by user ──────────────────────────────────────────────────

    async def get_by_usuario(self, usuario_id: uuid.UUID) -> list[Asignacion]:
        """Return all non-deleted assignments for a given user.

        Args:
            usuario_id: The user's UUID.

        Returns:
            List of ``Asignacion`` instances.
        """
        query = (
            select(Asignacion)
            .where(
                Asignacion.usuario_id == usuario_id,
                Asignacion.deleted_at.is_(None),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_active_by_usuario(self, usuario_id: uuid.UUID, reference_date: date | None = None) -> list[Asignacion]:
        """Return currently valid assignments for a user.

        Filters by ``desde <= reference_date AND (hasta IS NULL OR hasta >= reference_date)``.

        Args:
            usuario_id: The user's UUID.
            reference_date: The date to check validity against (defaults to today).

        Returns:
            List of valid (non-expired) ``Asignacion`` instances.
        """
        ref = reference_date or date.today()
        query = (
            select(Asignacion)
            .where(
                Asignacion.usuario_id == usuario_id,
                Asignacion.deleted_at.is_(None),
                Asignacion.desde <= ref,
                Asignacion.hasta.is_(None) | (Asignacion.hasta >= ref),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    # ── Filtered listing ───────────────────────────────────────────────

    async def get_many_with_filters(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        rol_id: uuid.UUID | None = None,
        vigente: bool | None = None,
        include_deleted: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Asignacion]:
        """Retrieve assignments with optional filtering.

        Args:
            usuario_id: Filter by assigned user.
            materia_id: Filter by subject.
            carrera_id: Filter by program.
            rol_id: Filter by role.
            vigente: If True, return only current assignments. If False,
                     return only expired. If None, return all.
            include_deleted: If True, include soft-deleted records.
            limit: Maximum number of records to return.
            offset: Number of records to skip.

        Returns:
            List of matching ``Asignacion`` instances.
        """
        query = select(Asignacion)
        query = self._apply_tenant_scope(query)
        if not include_deleted:
            query = query.where(Asignacion.deleted_at.is_(None))
        if usuario_id is not None:
            query = query.where(Asignacion.usuario_id == usuario_id)
        if materia_id is not None:
            query = query.where(Asignacion.materia_id == materia_id)
        if carrera_id is not None:
            query = query.where(Asignacion.carrera_id == carrera_id)
        if cohorte_id is not None:
            query = query.where(Asignacion.cohorte_id == cohorte_id)
        if rol_id is not None:
            query = query.where(Asignacion.rol_id == rol_id)
        if vigente is True:
            today = date.today()
            query = query.where(
                Asignacion.desde <= today,
                Asignacion.hasta.is_(None) | (Asignacion.hasta >= today),
            )
        elif vigente is False:
            today = date.today()
            query = query.where(
                Asignacion.hasta.isnot(None),
                Asignacion.hasta < today,
            )
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    # ── Team-level queries ─────────────────────────────────────────────

    async def get_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
    ) -> list[Asignacion]:
        """Return all non-deleted assignments for a team tuple
        ``(materia_id, carrera_id, cohorte_id)`` within the tenant scope.

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.

        Returns:
            List of ``Asignacion`` instances.
        """
        query = (
            select(Asignacion)
            .where(
                Asignacion.materia_id == materia_id,
                Asignacion.carrera_id == carrera_id,
                Asignacion.cohorte_id == cohorte_id,
                Asignacion.deleted_at.is_(None),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def batch_create(self, asignaciones: list[Asignacion]) -> list[Asignacion]:
        """Persist multiple assignments in a single transaction.

        All assignments are flushed together; if any fails (e.g. FK violation)
        the entire batch is rolled back.

        Args:
            asignaciones: List of ``Asignacion`` instances to persist.

        Returns:
            The same list with generated fields (id, created_at) populated.
        """
        self.session.add_all(asignaciones)
        await self.session.flush()
        for a in asignaciones:
            await self.session.refresh(a)
        return asignaciones

    async def update_vigencia_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> int:
        """Update validity dates for all assignments in a team.

        Only non-``None`` fields are applied (partial update).

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.
            desde: New start date (or ``None`` to preserve).
            hasta: New end date (or ``None`` to preserve).

        Returns:
            Number of affected assignments.
        """
        query = (
            select(Asignacion)
            .where(
                Asignacion.materia_id == materia_id,
                Asignacion.carrera_id == carrera_id,
                Asignacion.cohorte_id == cohorte_id,
                Asignacion.deleted_at.is_(None),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        asignaciones = list(result.unique().scalars().all())

        for a in asignaciones:
            if desde is not None:
                a.desde = desde
            if hasta is not None:
                a.hasta = hasta

        if asignaciones:
            await self.session.flush()
        return len(asignaciones)

    async def validate_usuarios_en_tenant(
        self, usuario_ids: list[uuid.UUID],
    ) -> set[uuid.UUID]:
        """Return the subset of *usuario_ids* that exist in the current tenant.

        Args:
            usuario_ids: List of user UUIDs to validate.

        Returns:
            Set of UUIDs that belong to the current tenant.
        """
        from app.models.user import User

        # NOTE: Must NOT use _apply_tenant_scope here because that method
        # filters by self._model.tenant_id (Asignacion), not User.tenant_id.
        query = (
            select(User.id)
            .where(
                User.id.in_(usuario_ids),
                User.deleted_at.is_(None),
            )
        )
        if self._tenant_id is not None:
            query = query.where(User.tenant_id == self._tenant_id)
        result = await self.session.execute(query)
        return set(result.scalars().all())

    async def count_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
    ) -> int:
        """Count non-deleted assignments for a team tuple.

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.

        Returns:
            Number of assignments.
        """
        from sqlalchemy import func

        query = (
            select(func.count(Asignacion.id))
            .where(
                Asignacion.materia_id == materia_id,
                Asignacion.carrera_id == carrera_id,
                Asignacion.cohorte_id == cohorte_id,
                Asignacion.deleted_at.is_(None),
            )
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.scalar() or 0


__all__ = ["AsignacionRepository"]

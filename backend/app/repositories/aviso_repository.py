"""AvisoRepository — tenant-scoped CRUD with visibility filtering and acknowledgment.

Extends ``BaseRepository[Aviso]`` with:
- Visibility query that filters by tenant, alcance, user context, and vigencia.
- Acknowledgment operations (confirm, status, count, list).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.aviso import AcknowledgmentAviso, Aviso
from app.models.enums import SeveridadAviso
from app.repositories.base import BaseRepository


class AvisoRepository(BaseRepository[Aviso]):
    """Repository for ``Aviso`` entities with tenant isolation."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id)

    @property
    def _model(self) -> type[Aviso]:
        return Aviso

    # ── Visibility query ─────────────────────────────────────────────

    async def list_visibles(
        self,
        usuario_id: uuid.UUID | None = None,
        roles: list[str] | None = None,
        materia_ids: list[uuid.UUID] | None = None,
        cohorte_ids: list[uuid.UUID] | None = None,
    ) -> list[Aviso]:
        """Return avisos visible to a given user in a single SQL query.

        Filters by:
        - repository's tenant scope
        - ``activo = true``
        - ``deleted_at IS NULL``
        - ``inicio_en <= NOW()``
        - ``fin_en IS NULL OR fin_en >= NOW()``
        - Alcance visibility (Global, PorMateria, PorCohorte, PorRol)

        Results ordered by: severity (Critico first), ``orden ASC``,
        ``inicio_en DESC``.

        Args:
            usuario_id: Unused in filtering (future use), kept for API compatibility.
            roles: List of role names for PorRol filtering.
            materia_ids: List of materia UUIDs for PorMateria filtering.
            cohorte_ids: List of cohorte UUIDs for PorCohorte filtering.

        Returns:
            List of visible ``Aviso`` instances ordered by priority.
        """
        now = datetime.now(timezone.utc)
        roles = roles or []
        materia_ids = materia_ids or []
        cohorte_ids = cohorte_ids or []

        query = select(self._model)

        # Tenant scope
        query = self._apply_tenant_scope(query)

        # Active and not deleted
        query = query.where(
            self._model.activo.is_(True),  # type: ignore[union-attr]
            self._model.deleted_at.is_(None),  # type: ignore[union-attr]
        )

        # Window of visibility
        query = query.where(
            self._model.inicio_en <= now,  # type: ignore[union-attr]
        )
        query = query.where(
            (self._model.fin_en.is_(None))  # type: ignore[union-attr]
            | (self._model.fin_en >= now)  # type: ignore[union-attr]
        )

        # Alcance visibility conditions
        from sqlalchemy import or_

        alcance_conditions = [
            self._model.alcance == "Global",  # type: ignore[union-attr]
        ]

        if materia_ids:
            alcance_conditions.append(
                (self._model.alcance == "PorMateria")  # type: ignore[union-attr]
                & self._model.materia_id.in_(materia_ids)  # type: ignore[union-attr]
            )

        if cohorte_ids:
            alcance_conditions.append(
                (self._model.alcance == "PorCohorte")  # type: ignore[union-attr]
                & self._model.cohorte_id.in_(cohorte_ids)  # type: ignore[union-attr]
            )

        # PorRol: rol_destino IS NULL (all roles) OR user has matching role
        if roles:
            role_conditions = []
            for role in roles:
                role_conditions.append(
                    self._model.rol_destino.contains(role)  # type: ignore[union-attr]
                )
            alcance_conditions.append(
                (self._model.alcance == "PorRol")  # type: ignore[union-attr]
                & (
                    self._model.rol_destino.is_(None)  # type: ignore[union-attr]
                    | or_(*role_conditions)
                )
            )
        else:
            alcance_conditions.append(
                (self._model.alcance == "PorRol")  # type: ignore[union-attr]
                & self._model.rol_destino.is_(None)  # type: ignore[union-attr]
            )

        query = query.where(or_(*alcance_conditions))

        # Order by severity (Critico=0, Advertencia=1, Info=2), then orden ASC, then inicio_en DESC
        severity_order = case(
            (self._model.severidad == SeveridadAviso.CRITICO.value, 0),  # type: ignore[union-attr]
            (self._model.severidad == SeveridadAviso.ADVERTENCIA.value, 1),  # type: ignore[union-attr]
            else_=2,
        )
        query = query.order_by(
            severity_order,
            self._model.orden.asc(),  # type: ignore[union-attr]
            self._model.inicio_en.desc(),  # type: ignore[union-attr]
        )

        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    # ── Acknowledgment operations ─────────────────────────────────────

    async def confirmar_ack(self, aviso_id: uuid.UUID, usuario_id: uuid.UUID) -> AcknowledgmentAviso:
        """Create an acknowledgment record, idempotently.

        If the record already exists for this ``(aviso_id, usuario_id)``
        pair, returns the existing one without error.

        Args:
            aviso_id: UUID of the aviso being acknowledged.
            usuario_id: UUID of the user confirming.

        Returns:
            The ``AcknowledgmentAviso`` record (new or existing).
        """
        existing = await self.get_ack_status(aviso_id, usuario_id)
        if existing is not None:
            return existing

        ack = AcknowledgmentAviso(
            aviso_id=aviso_id,
            usuario_id=usuario_id,
            confirmado_at=datetime.now(timezone.utc),
        )
        self.session.add(ack)
        await self.session.flush()
        await self.session.refresh(ack)
        return ack

    async def get_ack_status(
        self, aviso_id: uuid.UUID, usuario_id: uuid.UUID,
    ) -> AcknowledgmentAviso | None:
        """Return the acknowledgment record for a user+aviso pair.

        Args:
            aviso_id: UUID of the aviso.
            usuario_id: UUID of the user.

        Returns:
            ``AcknowledgmentAviso`` if found, ``None`` otherwise.
        """
        query = select(AcknowledgmentAviso).where(
            AcknowledgmentAviso.aviso_id == aviso_id,
            AcknowledgmentAviso.usuario_id == usuario_id,
            AcknowledgmentAviso.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def count_acks(self, aviso_id: uuid.UUID) -> int:
        """Return the total number of confirmations for an aviso.

        Args:
            aviso_id: UUID of the aviso.

        Returns:
            Integer count of confirmations.
        """
        query = select(func.count()).where(
            AcknowledgmentAviso.aviso_id == aviso_id,
            AcknowledgmentAviso.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.scalar_one()

    async def list_acks(self, aviso_id: uuid.UUID) -> list[AcknowledgmentAviso]:
        """Return all acknowledgment records for an aviso.

        Args:
            aviso_id: UUID of the aviso.

        Returns:
            List of ``AcknowledgmentAviso`` records.
        """
        query = (
            select(AcknowledgmentAviso)
            .where(
                AcknowledgmentAviso.aviso_id == aviso_id,
                AcknowledgmentAviso.deleted_at.is_(None),
            )
            .order_by(AcknowledgmentAviso.confirmado_at.asc())
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

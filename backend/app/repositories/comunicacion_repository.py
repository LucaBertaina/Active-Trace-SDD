"""ComunicacionRepository — tenant-scoped CRUD for communication records.

Extends ``BaseRepository[Comunicacion]`` with batch operations,
FOR UPDATE SKIP LOCKED queries for worker dispatch, and lote-level
approve/reject operations.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import update
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comunicacion import Comunicacion
from app.models.enums import EstadoComunicacion
from app.models.materia import Materia
from app.models.user import User
from app.repositories.base import BaseRepository


class ComunicacionRepository(BaseRepository[Comunicacion]):
    """Repository for ``Comunicacion`` entities with tenant isolation."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id)

    @property
    def _model(self) -> type[Comunicacion]:
        return Comunicacion

    async def create_many(self, entities: list[Comunicacion]) -> list[Comunicacion]:
        """Batch insert multiple communications in a single flush.

        Args:
            entities: List of unsaved ``Comunicacion`` instances.

        Returns:
            The list of persisted entities with generated fields populated.
        """
        self.session.add_all(entities)
        await self.session.flush()
        for entity in entities:
            await self.session.refresh(entity)
        return entities

    async def get_by_lote(
        self, lote_id: uuid.UUID, tenant_id: uuid.UUID,
    ) -> list[Comunicacion]:
        """Get all communications for a given lote within tenant scope."""
        from sqlalchemy import select

        query = (
            select(self._model)
            .where(
                self._model.lote_id == lote_id,
                self._model.tenant_id == tenant_id,
                self._model.deleted_at.is_(None),
            )
            .order_by(self._model.created_at)
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_lotes_summary(
        self, tenant_id: uuid.UUID,
    ) -> list[dict]:
        """Aggregate lote statistics for the tenant.

        Returns:
            List of dicts with keys: lote_id, total, pendientes, enviados,
            errores, cancelados.
        """
        from sqlalchemy import func as sa_func, select

        query = (
            select(
                self._model.lote_id,
                sa_func.count().label("total"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.PENDIENTE.value, sa_func.Integer)  # noqa: E501
                ).label("pendientes"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.ENVIADO.value, sa_func.Integer)  # noqa: E501
                ).label("enviados"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.ERROR.value, sa_func.Integer)  # noqa: E501
                ).label("errores"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.CANCELADO.value, sa_func.Integer)  # noqa: E501
                ).label("cancelados"),
            )
            .where(
                self._model.tenant_id == tenant_id,
                self._model.deleted_at.is_(None),
            )
            .group_by(self._model.lote_id)
            .order_by(sa_func.max(self._model.created_at).desc())
        )
        result = await self.session.execute(query)
        rows = result.all()
        return [
            {
                "lote_id": row.lote_id,
                "total": row.total,
                "pendientes": row.pendientes or 0,
                "enviados": row.enviados or 0,
                "errores": row.errores or 0,
                "cancelados": row.cancelados or 0,
            }
            for row in rows
        ]

    async def get_pendientes_para_despachar(
        self,
        tenant_id: uuid.UUID,
        batch_size: int = 20,
        requiere_aprobacion: bool = False,
    ) -> list[Comunicacion]:
        """Get pending communications eligible for dispatch.

        Uses ``FOR UPDATE SKIP LOCKED`` for concurrency safety.

        A record is eligible if:
        - estado = 'Pendiente'
        - AND (requiere_aprobacion = false OR aprobado_por IS NOT NULL)

        Args:
            tenant_id: Tenant scope filter.
            batch_size: Maximum records to return.
            requiere_aprobacion: Whether this tenant requires approval.

        Returns:
            List of up to *batch_size* Comunicacion instances.
        """
        from sqlalchemy import select, text

        conditions = [
            self._model.tenant_id == tenant_id,
            self._model.estado == EstadoComunicacion.PENDIENTE,
            self._model.deleted_at.is_(None),
        ]

        if requiere_aprobacion:
            conditions.append(self._model.aprobado_por.isnot(None))

        query = (
            select(self._model)
            .where(*conditions)
            .order_by(self._model.created_at.asc())
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_stuck_enviando(
        self, timeout_minutes: int = 5,
    ) -> list[Comunicacion]:
        """Detect messages stuck in Enviando beyond the timeout.

        Args:
            timeout_minutes: Minutes after which a message is considered stuck.

        Returns:
            List of Comunicacion instances stuck in Enviando.
        """
        from sqlalchemy import select

        cutoff = datetime.now(timezone.utc) - timedelta(minutes=timeout_minutes)
        query = (
            select(self._model)
            .where(
                self._model.estado == EstadoComunicacion.ENVIANDO,
                self._model.updated_at < cutoff,
                self._model.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def update_estado(
        self,
        comunicacion_id: uuid.UUID,
        nuevo_estado: EstadoComunicacion,
        error_msg: str | None = None,
        enviado_at: datetime | None = None,
    ) -> Comunicacion | None:
        """Update the state of a communication record.

        Args:
            comunicacion_id: UUID of the record.
            nuevo_estado: Target state.
            error_msg: Set if transitioning to Error.
            enviado_at: Set if transitioning to Enviado.

        Returns:
            The updated record, or None if not found.
        """
        entity = await self.get(comunicacion_id)
        if entity is None:
            return None
        entity.transicionar_estado(nuevo_estado)
        if error_msg is not None:
            entity.error_msg = error_msg
        if enviado_at is not None:
            entity.enviado_at = enviado_at
        await self.session.flush()
        return entity

    async def aprobar_lote(
        self, lote_id: uuid.UUID, aprobado_por: uuid.UUID,
    ) -> int:
        """Approve all Pendiente communications in a lote.

        Transitions all Pendiente records in the lote to Enviando.

        Args:
            lote_id: The batch UUID.
            aprobado_por: UUID of the approving user.

        Returns:
            Number of records approved.
        """
        from sqlalchemy import select

        query = (
            select(self._model)
            .where(
                self._model.lote_id == lote_id,
                self._model.estado == EstadoComunicacion.PENDIENTE,
                self._model.deleted_at.is_(None),
            )
            .with_for_update()
        )
        result = await self.session.execute(query)
        records = list(result.unique().scalars().all())

        for record in records:
            record.estado = EstadoComunicacion.ENVIANDO
            record.aprobado_por = aprobado_por

        await self.session.flush()
        return len(records)

    async def rechazar_lote(self, lote_id: uuid.UUID) -> int:
        """Reject all Pendiente communications in a lote.

        Transitions all Pendiente records in the lote to Cancelado.

        Args:
            lote_id: The batch UUID.

        Returns:
            Number of records rejected.
        """
        from sqlalchemy import select

        query = (
            select(self._model)
            .where(
                self._model.lote_id == lote_id,
                self._model.estado == EstadoComunicacion.PENDIENTE,
                self._model.deleted_at.is_(None),
            )
            .with_for_update()
        )
        result = await self.session.execute(query)
        records = list(result.unique().scalars().all())

        for record in records:
            record.estado = EstadoComunicacion.CANCELADO

        await self.session.flush()
        return len(records)

    async def cancelar(
        self, comunicacion_id: uuid.UUID, tenant_id: uuid.UUID,
    ) -> Comunicacion | None:
        """Cancel an individual communication.

        Only Pendiente communications can be cancelled.

        Args:
            comunicacion_id: UUID of the record.
            tenant_id: Tenant scope.

        Returns:
            The updated record, or None if not found.

        Raises:
            ValueError: If the communication is not in Pendiente state.
        """
        entity = await self.get(comunicacion_id)
        if entity is None:
            return None
        if entity.tenant_id != tenant_id:
            return None
        entity.transicionar_estado(EstadoComunicacion.CANCELADO)
        await self.session.flush()
        return entity

    async def get_status_distribution(
        self,
        *,
        tenant_id: uuid.UUID,
        materia_ids: list[uuid.UUID] | None = None,
        desde: str | None = None,
        hasta: str | None = None,
        enviado_por: uuid.UUID | None = None,
    ) -> list[dict]:
        """Group communications by estado, enviado_por and materia_id.

        Args:
            tenant_id: REQUIRED — scope results to a single tenant.
            materia_ids: Optional list of materia UUIDs to filter by.
            desde: Optional start datetime (ISO 8601, inclusive).
            hasta: Optional end datetime (ISO 8601, inclusive).
            enviado_por: Optional filter by sender UUID.

        Returns:
            List of dicts with ``enviado_por``, ``materia_id``, ``estado``
            and ``total`` (int), ordered by enviado_por, materia_id, estado.
        """
        from sqlalchemy import func as sa_func, select

        query = (
            select(
                self._model.enviado_por,
                self._model.materia_id,
                self._model.estado,
                sa_func.count().label("total"),
                User.nombre.label("user_nombre"),
                User.apellidos.label("user_apellidos"),
                Materia.nombre.label("materia_nombre"),
            )
            .join(User, self._model.enviado_por == User.id)
            .outerjoin(Materia, self._model.materia_id == Materia.id)
            .where(
                self._model.tenant_id == tenant_id,
                self._model.deleted_at.is_(None),
            )
        )

        if materia_ids is not None:
            query = query.where(self._model.materia_id.in_(materia_ids))
        if enviado_por is not None:
            query = query.where(self._model.enviado_por == enviado_por)
        if desde is not None:
            desde_dt = datetime.fromisoformat(desde)
            query = query.where(self._model.created_at >= desde_dt)
        if hasta is not None:
            hasta_dt = datetime.fromisoformat(hasta)
            query = query.where(self._model.created_at <= hasta_dt)

        query = query.group_by(
            self._model.enviado_por, self._model.materia_id, self._model.estado,
            User.nombre, User.apellidos, Materia.nombre,
        )
        query = query.order_by(
            self._model.enviado_por, self._model.materia_id, self._model.estado,
        )

        result = await self.session.execute(query)
        rows = result.all()
        return [
            {
                "enviado_por": row.enviado_por,
                "materia_id": row.materia_id,
                "estado": row.estado.value if hasattr(row.estado, "value") else row.estado,
                "total": row.total,
                "docente_nombre": f"{row.user_nombre} {row.user_apellidos}".strip(),
                "materia_nombre": row.materia_nombre,
            }
            for row in rows
        ]

    async def count_by_lote(
        self, lote_id: uuid.UUID, tenant_id: uuid.UUID,
    ) -> dict[str, int]:
        """Get statistics for a specific lote.

        Args:
            lote_id: The batch UUID.
            tenant_id: Tenant scope.

        Returns:
            Dict with keys: total, pendientes, enviados, errores, cancelados.
        """
        from sqlalchemy import func as sa_func, select

        query = (
            select(
                sa_func.count().label("total"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.PENDIENTE.value, sa_func.Integer)
                ).label("pendientes"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.ENVIADO.value, sa_func.Integer)
                ).label("enviados"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.ERROR.value, sa_func.Integer)
                ).label("errores"),
                sa_func.sum(
                    sa_func.cast(self._model.estado == EstadoComunicacion.CANCELADO.value, sa_func.Integer)
                ).label("cancelados"),
            )
            .where(
                self._model.lote_id == lote_id,
                self._model.tenant_id == tenant_id,
                self._model.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        row = result.one()
        return {
            "total": row.total,
            "pendientes": row.pendientes or 0,
            "enviados": row.enviados or 0,
            "errores": row.errores or 0,
            "cancelados": row.cancelados or 0,
        }

"""HiloMensaje repository — tenant-scoped CRUD with JSONB participant filtering.

Uses PostgreSQL JSONB ``@>`` containment operator to find threads where a
given user is a participant.
"""

from __future__ import annotations

import uuid

from sqlalchemy import cast, select, func, literal
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.hilo_mensaje import HiloMensaje
from app.models.mensaje import Mensaje
from app.repositories.base import BaseRepository


class HiloMensajeRepository(BaseRepository[HiloMensaje]):
    """Tenant-scoped repository for HiloMensaje entities."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id=tenant_id)

    @property
    def _model(self) -> type[HiloMensaje]:
        return HiloMensaje

    async def list_by_participant(self, user_id: uuid.UUID) -> list[HiloMensaje]:
        """List all threads where the given user is a participant.

        Uses the JSONB ``@>`` containment operator::

            WHERE hilo_mensaje.participantes @> '["<user_id>"]'::jsonb

        Args:
            user_id: The user UUID to filter by.

        Returns:
            List of HiloMensaje instances, ordered by updated_at descending.
        """
        query = (
            select(HiloMensaje)
            .where(
                HiloMensaje.participantes.cast(JSONB).contains(
                    cast([str(user_id)], JSONB)
                ),
                HiloMensaje.deleted_at.is_(None),
            )
            .order_by(HiloMensaje.updated_at.desc())
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_with_mensajes(self, hilo_id: uuid.UUID) -> HiloMensaje | None:
        """Retrieve a thread with its messages eagerly loaded.

        Args:
            hilo_id: The thread UUID.

        Returns:
            The HiloMensaje with messages loaded, or None.
        """
        query = (
            select(HiloMensaje)
            .where(HiloMensaje.id == hilo_id, HiloMensaje.deleted_at.is_(None))
            .options(joinedload(HiloMensaje.mensajes))
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def count_no_leidos(
        self, hilo_id: uuid.UUID, user_id: uuid.UUID,
    ) -> int:
        """Count unread messages in a thread for a given user.

        Args:
            hilo_id: The thread UUID.
            user_id: The user UUID (messages from other users that are unread).

        Returns:
            Number of unread messages.
        """
        query = (
            select(func.count())
            .select_from(Mensaje)
            .where(
                Mensaje.hilo_id == hilo_id,
                Mensaje.remitente_id != user_id,
                Mensaje.leido_at.is_(None),
                Mensaje.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one() or 0


__all__ = ["HiloMensajeRepository"]

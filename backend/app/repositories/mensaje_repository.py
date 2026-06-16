"""Mensaje repository — tenant-scoped CRUD for individual messages.

Supports creating messages, listing by thread, and marking messages
as read (setting ``leido_at``).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.mensaje import Mensaje
from app.repositories.base import BaseRepository


class MensajeRepository(BaseRepository[Mensaje]):
    """Tenant-scoped repository for Mensaje entities."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID | None = None) -> None:
        super().__init__(session, tenant_id=tenant_id)

    @property
    def _model(self) -> type[Mensaje]:
        return Mensaje

    async def list_by_hilo(self, hilo_id: uuid.UUID) -> list[Mensaje]:
        """List all messages in a thread, ordered by created_at.

        Args:
            hilo_id: The thread UUID.

        Returns:
            List of Mensaje instances ordered by created_at ascending.
        """
        query = (
            select(Mensaje)
            .where(
                Mensaje.hilo_id == hilo_id,
                Mensaje.deleted_at.is_(None),
            )
            .order_by(Mensaje.created_at.asc())
        )
        query = self._apply_tenant_scope(query)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def marcar_leidos(
        self, hilo_id: uuid.UUID, user_id: uuid.UUID,
    ) -> int:
        """Mark all messages from other users as read in a thread.

        Sets ``leido_at = now()`` for messages where:
        - ``hilo_id`` matches
        - ``remitente_id != user_id`` (don't mark own messages)
        - ``leido_at IS NULL``

        Args:
            hilo_id: The thread UUID.
            user_id: The current user UUID (their own messages are skipped).

        Returns:
            Number of messages marked as read.
        """
        now = datetime.now(timezone.utc)
        query = (
            update(Mensaje)
            .where(
                Mensaje.hilo_id == hilo_id,
                Mensaje.remitente_id != user_id,
                Mensaje.leido_at.is_(None),
                Mensaje.deleted_at.is_(None),
            )
            .values(leido_at=now)
        )
        result = await self.session.execute(query)
        await self.session.flush()
        return result.rowcount


__all__ = ["MensajeRepository"]

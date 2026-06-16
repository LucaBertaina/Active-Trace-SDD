"""HiloMensaje ORM model — a conversation thread for internal messaging.

Each ``HiloMensaje`` belongs to a tenant and has a list of participants
stored as a JSONB array of UUIDs. Messages within the thread are stored
in the ``Mensaje`` model.
"""

from __future__ import annotations

import uuid

from sqlalchemy import String, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimeStampedMixin, TenantScopedMixin


class HiloMensaje(Base, TimeStampedMixin, TenantScopedMixin):
    """A conversation thread (inbox message thread).

    Attributes:
        id: UUID primary key (via TimeStampedMixin).
        tenant_id: FK → tenant.id (via TenantScopedMixin).
        asunto: Subject line of the thread.
        participantes: JSONB array of participant user UUIDs.
        mensajes: List of Mensaje instances in this thread.
    """

    __tablename__ = "hilo_mensaje"

    asunto: Mapped[str] = mapped_column(
        String(200), nullable=False,
    )
    participantes: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]",
        comment="JSONB array of participant UUIDs (stored as strings)",
    )

    # ── Relationships ──────────────────────────────────────────────────
    mensajes: Mapped[list["Mensaje"]] = relationship(
        "Mensaje", back_populates="hilo",
        cascade="all, delete-orphan",
        order_by="Mensaje.created_at",
    )

    __table_args__ = (
        Index("ix_hilo_mensaje_participantes_gin", participantes, postgresql_using="gin"),
    )

    def __repr__(self) -> str:
        return f"<HiloMensaje id={self.id} asunto={self.asunto!r}>"

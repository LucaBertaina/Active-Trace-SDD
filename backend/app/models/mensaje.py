"""Mensaje ORM model — an individual message within a HiloMensaje thread.

Each ``Mensaje`` belongs to a tenant, a thread (HiloMensaje), and has a
sender (User).  ``leido_at`` is set when the recipient reads the message.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimeStampedMixin, TenantScopedMixin


class Mensaje(Base, TimeStampedMixin, TenantScopedMixin):
    """An individual message within a conversation thread.

    Attributes:
        id: UUID primary key (via TimeStampedMixin).
        tenant_id: FK → tenant.id (via TenantScopedMixin).
        hilo_id: FK → hilo_mensaje.id.
        remitente_id: FK → user.id (sender).
        contenido: Message body text.
        leido_at: Timestamp when the recipient first read this message.
        hilo: ORM relationship to the parent HiloMensaje.
        remitente: ORM relationship to the sender User.
    """

    __tablename__ = "mensaje"

    hilo_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hilo_mensaje.id"), nullable=False,
    )
    remitente_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    contenido: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    leido_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None,
    )

    # ── Relationships ──────────────────────────────────────────────────
    hilo: Mapped["HiloMensaje"] = relationship(
        "HiloMensaje", back_populates="mensajes",
    )
    remitente: Mapped["User"] = relationship(
        "User", lazy="joined",
    )

    __table_args__ = (
        Index("ix_mensaje_hilo_id", hilo_id),
    )

    def __repr__(self) -> str:
        return (
            f"<Mensaje id={self.id} hilo_id={self.hilo_id}"
            f" remitente_id={self.remitente_id}>"
        )

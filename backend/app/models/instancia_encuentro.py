"""InstanciaEncuentro ORM model — a concrete occurrence of an encuentro.

Each ``InstanciaEncuentro`` represents a single, concrete encuentro instance
with its own state, date, and metadata. Instances can be:

- Generated from a ``SlotEncuentro`` (recurrent or unique).
- Standalone (``slot_id`` is NULL — for future flexibility).

The model supports RN-14: each instance has independent state
(Programado → Realizado | Cancelado) and metadata (meet_url, video_url,
comentario), independent from its slot and from other instances.
"""

from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import Date, Enum as SAEnum, ForeignKey, String, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoEncuentro, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class InstanciaEncuentro(Base, TimeStampedMixin, TenantScopedMixin):
    """Concrete encuentro instance with independent state and metadata."""

    __tablename__ = "instancia_encuentro"

    slot_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("slot_encuentro.id", ondelete="SET NULL", name="fk_instancia_encuentro_slot"),
        nullable=True,
        default=None,
    )
    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_instancia_encuentro_materia"),
        nullable=False,
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    hora: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    estado: Mapped[EstadoEncuentro] = mapped_column(
        SAEnum(EstadoEncuentro, name="estado_encuentro", values_callable=enum_value),
        nullable=False,
        default=EstadoEncuentro.PROGRAMADO,
    )
    meet_url: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    comentario: Mapped[str | None] = mapped_column(String(1000), nullable=True, default=None)

    def __repr__(self) -> str:
        return (
            f"<InstanciaEncuentro id={self.id} fecha={self.fecha} "
            f"estado={self.estado.value}>"
        )


__all__ = ["InstanciaEncuentro"]

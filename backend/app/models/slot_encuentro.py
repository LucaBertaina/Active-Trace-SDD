"""SlotEncuentro ORM model — scheduled encuentro slot (recurrent or unique).

A ``SlotEncuentro`` represents the planning of an encuentro (virtual class).
It can be:

- **Recurrent**: has ``dia_semana``, ``fecha_inicio``, and ``cant_semanas > 0``.
  The service generates N ``InstanciaEncuentro`` records when the slot is created.
- **Unique**: has ``fecha_unica`` set and ``cant_semanas = 0``.
  Exactly one ``InstanciaEncuentro`` is generated.

Each slot belongs to a materia and is created by a user (via ``asignacion_id``).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time

from sqlalchemy import Date, DateTime, Enum as SAEnum, ForeignKey, Integer, String, Time, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import DiaSemana, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class SlotEncuentro(Base, TimeStampedMixin, TenantScopedMixin):
    """Planned encuentro slot — a template that generates concrete instances."""

    __tablename__ = "slot_encuentro"

    asignacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("asignacion.id", ondelete="RESTRICT", name="fk_slot_encuentro_asignacion"),
        nullable=False,
    )
    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_slot_encuentro_materia"),
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    hora: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    dia_semana: Mapped[DiaSemana | None] = mapped_column(
        SAEnum(DiaSemana, name="dia_semana", values_callable=enum_value),
        nullable=True,
        default=None,
    )
    fecha_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    cant_semanas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fecha_unica: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)
    meet_url: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    vig_desde: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
    )
    vig_hasta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None,
    )
    comentario: Mapped[str | None] = mapped_column(
        String(1000), nullable=True, default=None,
    )

    def __repr__(self) -> str:
        return (
            f"<SlotEncuentro id={self.id} titulo={self.titulo!r} "
            f"materia_id={self.materia_id}>"
        )


__all__ = ["SlotEncuentro"]

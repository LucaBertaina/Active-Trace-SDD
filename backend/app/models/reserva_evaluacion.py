"""ReservaEvaluacion ORM model — a student's reservation for an evaluation slot.

Each ``ReservaEvaluacion`` links a student (``alumno_id`` FK → ``user.id``)
to a ``TurnoEvaluacion``. A student can have at most one active reservation
per ``Evaluacion`` (checked in service layer, not DB constraint).

The unique constraint on ``(turno_id, alumno_id)`` prevents double-booking
the same slot at the database level.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoReserva, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class ReservaEvaluacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Student reservation for an evaluation time slot."""

    __tablename__ = "reserva_evaluacion"

    __table_args__ = (
        UniqueConstraint(
            "turno_id",
            "alumno_id",
            name="uq_reserva_evaluacion_turno_alumno",
        ),
    )

    turno_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("turno_evaluacion.id", ondelete="RESTRICT", name="fk_reserva_turno"),
        nullable=False,
    )
    alumno_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT", name="fk_reserva_alumno"),
        nullable=False,
    )
    estado: Mapped[EstadoReserva] = mapped_column(
        SAEnum(EstadoReserva, name="estado_reserva", values_callable=enum_value),
        nullable=False,
        default=EstadoReserva.ACTIVA,
    )

    def __repr__(self) -> str:
        return (
            f"<ReservaEvaluacion id={self.id} alumno_id={self.alumno_id} "
            f"estado={self.estado.value}>"
        )


__all__ = ["ReservaEvaluacion"]

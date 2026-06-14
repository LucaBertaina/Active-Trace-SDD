"""TurnoEvaluacion ORM model — an individual time slot within an evaluation call.

Each ``TurnoEvaluacion`` belongs to an ``Evaluacion`` and has a specific
date/time and a maximum capacity (cupo_maximo). The occupied count is derived
from the count of active ``ReservaEvaluacion`` records — never stored.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class TurnoEvaluacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Individual time slot for an evaluation with capacity limit."""

    __tablename__ = "turno_evaluacion"

    evaluacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluacion.id", ondelete="CASCADE", name="fk_turno_evaluacion"),
        nullable=False,
    )
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    cupo_maximo: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    def __repr__(self) -> str:
        return (
            f"<TurnoEvaluacion id={self.id} "
            f"fecha_hora={self.fecha_hora.isoformat()}>"
        )


__all__ = ["TurnoEvaluacion"]

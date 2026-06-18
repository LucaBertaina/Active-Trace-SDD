"""FechaAcademica ORM model — calendarised academic date for evaluations.

``FechaAcademica`` represents a scheduled academic event (exam, TP,
colloquium, retake) associated with a materia and cohorte. It is a
calendarisation concept — it records the date of an evaluation instance
without the operational logic of turnos, reservas, or resultados.

This is separate from ``Evaluacion`` (which is a convocatoria with slots
and reservations) even though they share similar attributes, because they
serve different purposes (F5.4 calendar vs. F7.3 convocatoria).
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, Enum as SAEnum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import TipoEvaluacion, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class FechaAcademica(Base, TimeStampedMixin, TenantScopedMixin):
    """Calendarised academic date for an evaluation."""

    __tablename__ = "fecha_academica"

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_fecha_academica_materia"),
        nullable=False,
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT", name="fk_fecha_academica_cohorte"),
        nullable=False,
    )
    tipo: Mapped[TipoEvaluacion] = mapped_column(
        SAEnum(TipoEvaluacion, name="tipo_evaluacion", values_callable=enum_value),
        nullable=False,
    )
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    periodo: Mapped[str] = mapped_column(String(20), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<FechaAcademica id={self.id} titulo={self.titulo!r} "
            f"fecha={self.fecha.isoformat()}>"
        )


__all__ = ["FechaAcademica"]

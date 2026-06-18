"""Evaluacion ORM model — an evaluation call (colloquium, exam, retake, etc.).

A ``Evaluacion`` represents a scheduled evaluation event (convocatoria) that
belongs to a materia and cohorte. It defines the type, instance name, and a
window of available days for reservation. It can have multiple ``TurnoEvaluacion``
slots and a ``PadronColoquio`` of invited students.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import TipoEvaluacion, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Evaluacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Evaluation call — a convocatoria for an exam, colloquium, etc."""

    __tablename__ = "evaluacion"

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_evaluacion_materia"),
        nullable=False,
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT", name="fk_evaluacion_cohorte"),
        nullable=False,
    )
    tipo: Mapped[TipoEvaluacion] = mapped_column(
        SAEnum(TipoEvaluacion, name="tipo_evaluacion", values_callable=enum_value),
        nullable=False,
    )
    instancia: Mapped[str] = mapped_column(String(200), nullable=False)
    dias_disponibles: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    def __repr__(self) -> str:
        return (
            f"<Evaluacion id={self.id} tipo={self.tipo.value} "
            f"instancia={self.instancia!r}>"
        )


__all__ = ["Evaluacion"]

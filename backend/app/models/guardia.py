"""Guardia ORM model — a tutoring/office-hours session recorded by TUTOR/PROFESOR.

A ``Guardia`` represents a scheduled period when a tutor or professor is
available for student attention. It is a single record with denormalized
FKs to materia, carrera, and cohorte (D4) to simplify cross-cutting queries.

States: Pendiente → Realizada | Cancelada.
"""

from __future__ import annotations

import uuid
from datetime import time

from sqlalchemy import Enum as SAEnum, ForeignKey, String, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import DiaSemana, EstadoGuardia, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Guardia(Base, TimeStampedMixin, TenantScopedMixin):
    """Tutoring/office-hours session record."""

    __tablename__ = "guardia"

    asignacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("asignacion.id", ondelete="RESTRICT", name="fk_guardia_asignacion"),
        nullable=False,
    )
    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_guardia_materia"),
        nullable=False,
    )
    carrera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrera.id", ondelete="RESTRICT", name="fk_guardia_carrera"),
        nullable=False,
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT", name="fk_guardia_cohorte"),
        nullable=False,
    )
    dia: Mapped[DiaSemana] = mapped_column(
        SAEnum(DiaSemana, name="dia_semana", values_callable=enum_value),
        nullable=False,
    )
    horario: Mapped[time] = mapped_column(Time(timezone=False), nullable=False)
    estado: Mapped[EstadoGuardia] = mapped_column(
        SAEnum(EstadoGuardia, name="estado_guardia", values_callable=enum_value),
        nullable=False,
        default=EstadoGuardia.PENDIENTE,
    )
    comentarios: Mapped[str | None] = mapped_column(String(1000), nullable=True, default=None)

    def __repr__(self) -> str:
        return (
            f"<Guardia id={self.id} materia_id={self.materia_id} "
            f"estado={self.estado.value}>"
        )


__all__ = ["Guardia"]

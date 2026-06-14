"""ResultadoEvaluacion ORM model — final grade for a student in an evaluation.

A ``ResultadoEvaluacion`` records the final grade (nota_final) for a student
in a specific evaluation. The grade is stored as text to support both numeric
("8") and qualitative ("Satisfactorio") formats.

There is at most one result per (evaluacion_id, alumno_id) — the service
layer upserts when needed.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class ResultadoEvaluacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Final grade result for a student in an evaluation."""

    __tablename__ = "resultado_evaluacion"

    evaluacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluacion.id", ondelete="CASCADE", name="fk_resultado_evaluacion"),
        nullable=False,
    )
    alumno_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT", name="fk_resultado_alumno"),
        nullable=False,
    )
    nota_final: Mapped[str] = mapped_column(String(50), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<ResultadoEvaluacion id={self.id} alumno_id={self.alumno_id} "
            f"nota={self.nota_final!r}>"
        )


__all__ = ["ResultadoEvaluacion"]

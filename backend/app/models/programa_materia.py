"""ProgramaMateria ORM model — official program document for a subject.

``ProgramaMateria`` represents the official syllabus / program document
associated with a materia, carrera, and cohorte. It is an append-only
documental entity — updates are not allowed (D1). To correct a program,
create a new one and soft-delete the previous.

This is separate from ``FechaAcademica`` (which is calendarisation of
evaluations), even though both reference materia and cohorte, because
they serve different purposes (documental repository vs. calendar).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class ProgramaMateria(Base, TimeStampedMixin, TenantScopedMixin):
    """Official program document for a subject."""

    __tablename__ = "programa_materia"

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT", name="fk_programa_materia_materia"),
        nullable=False,
    )
    carrera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrera.id", ondelete="RESTRICT", name="fk_programa_materia_carrera"),
        nullable=False,
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT", name="fk_programa_materia_cohorte"),
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    referencia_archivo: Mapped[str | None] = mapped_column(
        String(500), nullable=True, default=None,
    )
    cargado_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<ProgramaMateria id={self.id} titulo={self.titulo!r}>"
        )


__all__ = ["ProgramaMateria"]

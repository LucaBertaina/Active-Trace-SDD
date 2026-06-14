"""PadronColoquio ORM model — bridge table linking students to evaluation calls.

Each row represents a student who has been invited/convened to a specific
evaluation call (``Evaluacion``). This is separate from the general course
enrolment padron — a student may be enrolled in a course but not invited to
the colloquium, or vice versa.

The unique constraint on ``(evaluacion_id, alumno_id)`` ensures a student
is not invited twice to the same evaluation call.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class PadronColoquio(Base, TimeStampedMixin, TenantScopedMixin):
    """Bridge table: student convened to an evaluation call."""

    __tablename__ = "padron_coloquio"

    __table_args__ = (
        UniqueConstraint(
            "evaluacion_id",
            "alumno_id",
            name="uq_padron_coloquio_evaluacion_alumno",
        ),
    )

    evaluacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluacion.id", ondelete="CASCADE", name="fk_padron_coloquio_evaluacion"),
        nullable=False,
    )
    alumno_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT", name="fk_padron_coloquio_alumno"),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<PadronColoquio id={self.id} "
            f"evaluacion_id={self.evaluacion_id} alumno_id={self.alumno_id}>"
        )


__all__ = ["PadronColoquio"]

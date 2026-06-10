"""Asignacion ORM model — assignment of a user to a role in an academic context.

An ``Asignacion`` links a user to a role (and optionally to a specific
materia, carrera, cohorte and/or comisiones) with a validity period.
It is the foundation for team composition, teaching assignments, and
subsequent permission resolution (GAP-1).
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import ARRAY, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Asignacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Assignment of a user to a role with academic scope and validity.

    Attributes:
        usuario_id: FK → user.id — the assigned user.
        rol_id: FK → rol.id — the role assigned.
        materia_id: FK → materia.id (nullable) — specific subject scope.
        carrera_id: FK → carrera.id (nullable) — specific program scope.
        cohorte_id: FK → cohorte.id (nullable) — specific cohort scope.
        comisiones: Array of commission/group identifiers (e.g. ``["A", "B"]``).
        responsable_id: FK → user.id (nullable) — supervisor/manager.
        desde: Start date of the assignment validity period.
        hasta: End date of the assignment validity period (NULL = indefinite).
    """

    __tablename__ = "asignacion"

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
    )
    rol_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rol.id", ondelete="RESTRICT"),
        nullable=False,
    )
    materia_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("materia.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    carrera_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("carrera.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    cohorte_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    comisiones: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list,
    )
    responsable_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=True,
        default=None,
    )
    desde: Mapped[date] = mapped_column(Date, nullable=False)
    hasta: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)

    def __repr__(self) -> str:
        return (
            f"<Asignacion id={self.id} usuario_id={self.usuario_id} "
            f"rol_id={self.rol_id}>"
        )

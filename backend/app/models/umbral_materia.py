"""UmbralMateria ORM model — configurable pass threshold per teaching assignment.

An ``UmbralMateria`` defines the passing criteria for a specific teaching
assignment (``Asignacion``). Each docente can configure:
- A numeric percentage threshold (``umbral_pct``, default 60).
- A list of textual values considered passing (``valores_aprobatorios``).

If no ``UmbralMateria`` exists for a given assignment, the system falls
back to ``DEFAULT_UMBRAL_PCT`` (60) and ``DEFAULT_VALORES_APROBATORIOS``.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class UmbralMateria(Base, TimeStampedMixin, TenantScopedMixin):
    """Pass threshold configuration for a teaching assignment.

    Attributes:
        asignacion_id: FK → asignacion.id — the teaching assignment.
        umbral_pct: Numeric percentage threshold (default 60).
        valores_aprobatorios: JSONB list of textual passing values.
        updated_by_id: FK → user.id — who last updated this config.
    """

    __tablename__ = "umbral_materia"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "asignacion_id",
            name="uq_umbral_materia_tenant_asignacion",
        ),
    )

    asignacion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("asignacion.id"), nullable=False,
    )
    umbral_pct: Mapped[int] = mapped_column(
        Integer, nullable=False, default=60,
    )
    valores_aprobatorios: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False,
        default=lambda: ["Satisfactorio", "Supera lo esperado"],
    )
    updated_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<UmbralMateria id={self.id} asignacion_id={self.asignacion_id} "
            f"umbral_pct={self.umbral_pct}>"
        )


__all__ = [
    "UmbralMateria",
]

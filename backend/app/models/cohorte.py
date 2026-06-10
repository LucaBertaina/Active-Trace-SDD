"""Cohorte ORM model — a cohort/class group within a Carrera.

A Cohorte represents a specific class group (e.g. "AGO-2025", "MAR-2026")
that belongs to a Carrera and a Tenant. It has validity dates and can be
open-ended (vig_hasta = NULL).
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, Enum as SAEnum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import EstadoEntidad
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Cohorte(Base, TimeStampedMixin, TenantScopedMixin):
    """A cohort/class group within a Carrera.

    Attributes:
        carrera_id: FK → carrera.id.
        nombre: Short name, unique per tenant+carrera (e.g. "AGO-2025").
        anio: Start year (integer).
        vig_desde: Start date of validity period.
        vig_hasta: End date of validity period (NULL = open cohort).
        estado: Business state — ``ACTIVA`` or ``INACTIVA``.
    """

    __tablename__ = "cohorte"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "carrera_id", "nombre",
            name="uq_cohorte_tenant_carrera_nombre",
        ),
    )

    carrera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("carrera.id"), nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(50), nullable=False)
    anio: Mapped[int] = mapped_column(Integer, nullable=False)
    vig_desde: Mapped[date] = mapped_column(Date, nullable=False)
    vig_hasta: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)
    estado: Mapped[EstadoEntidad] = mapped_column(
        SAEnum(EstadoEntidad, name="estado_entidad", create_constraint=True),
        default=EstadoEntidad.ACTIVA,
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────────
    carrera: Mapped["Carrera"] = relationship(
        "Carrera", back_populates="cohortes", lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<Cohorte id={self.id} nombre='{self.nombre}' "
            f"carrera_id={self.carrera_id}>"
        )

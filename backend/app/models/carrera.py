"""Carrera ORM model — academic program (e.g. "TUPAD", "LIC_SE").

A Carrera represents a full academic program offered by a tenant.
It is the root entity for Cohorte and, indirectly, for Asignacion (C-07).
"""

from __future__ import annotations

import uuid

from sqlalchemy import Enum as SAEnum, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import EstadoEntidad
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Carrera(Base, TimeStampedMixin, TenantScopedMixin):
    """An academic program belonging to a tenant.

    Attributes:
        codigo: Short program code, unique per tenant (e.g. "TUPAD").
        nombre: Full program name (e.g. "Tecnicatura Universitaria en
            Programación y Administración de Datos").
        estado: Business state — ``ACTIVA`` or ``INACTIVA``.
    """

    __tablename__ = "carrera"
    __table_args__ = (
        UniqueConstraint("tenant_id", "codigo", name="uq_carrera_tenant_codigo"),
    )

    codigo: Mapped[str] = mapped_column(String(20), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    estado: Mapped[EstadoEntidad] = mapped_column(
        SAEnum(EstadoEntidad, name="estado_entidad", create_constraint=True),
        default=EstadoEntidad.ACTIVA,
        nullable=False,
    )

    # ── Relationships ──────────────────────────────────────────────
    cohortes: Mapped[list["Cohorte"]] = relationship(
        "Cohorte", back_populates="carrera", lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Carrera id={self.id} codigo='{self.codigo}' tenant_id={self.tenant_id}>"

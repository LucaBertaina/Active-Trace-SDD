"""Materia ORM model — a subject/course in the academic catalogue.

Materia is a **tenant-wide catalogue** entity: the same subject can be
taught in multiple carreras and cohortes through the Asignacion model
(to be built in C-07). It has no FK to Carrera or Cohorte directly.
"""

from __future__ import annotations

from sqlalchemy import Enum as SAEnum, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoEntidad
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Materia(Base, TimeStampedMixin, TenantScopedMixin):
    """A subject/course in the tenant-wide academic catalogue.

    Attributes:
        codigo: Subject code, unique per tenant (e.g. "PROG_I").
        nombre: Full subject name (e.g. "Programación I").
        estado: Business state — ``ACTIVA`` or ``INACTIVA``.
    """

    __tablename__ = "materia"
    __table_args__ = (
        UniqueConstraint("tenant_id", "codigo", name="uq_materia_tenant_codigo"),
    )

    codigo: Mapped[str] = mapped_column(String(20), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    grupo_plus: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None,
    )
    estado: Mapped[EstadoEntidad] = mapped_column(
        SAEnum(EstadoEntidad, name="estado_entidad", create_constraint=True),
        default=EstadoEntidad.ACTIVA,
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Materia id={self.id} codigo='{self.codigo}' tenant_id={self.tenant_id}>"

"""SalarioPlus ORM model — additional salary per group+role combination.

Each ``SalarioPlus`` record defines an additional amount (plus) paid to
a specific role when they teach a materia belonging to a particular group.
Groups are defined freely by each tenant (e.g. ``"LABORATORIO"``,
``"TRABAJO_FINAL"``) and matched via ``Materia.grupo_plus``.

This implements the accumulation rule RN-33: if a docente has multiple
comisiones whose materia belongs to the same group, the plus accumulates
per comision (no cap in MVP).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class SalarioPlus(Base, TimeStampedMixin, TenantScopedMixin):
    """Additional salary (plus) for a group+role combination.

    Attributes:
        grupo: Group key as plain string (e.g. ``"LABORATORIO"``).
        rol: Role name as plain string (e.g. ``"PROFESOR"``).
        descripcion: Optional human-readable description.
        monto: Additional amount per comision.
        desde: Start date of validity.
        hasta: End date of validity (NULL = open-ended).
    """

    __tablename__ = "salario_plus"

    grupo: Mapped[str] = mapped_column(String(50), nullable=False)
    rol: Mapped[str] = mapped_column(String(50), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    monto: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    desde: Mapped[date] = mapped_column(Date, nullable=False)
    hasta: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)

    def __repr__(self) -> str:
        return (
            f"<SalarioPlus id={self.id} grupo='{self.grupo}' "
            f"rol='{self.rol}' monto={self.monto}>"
        )

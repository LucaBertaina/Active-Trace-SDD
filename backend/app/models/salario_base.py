"""SalarioBase ORM model — base salary configuration per role.

Each ``SalarioBase`` record defines the base monthly salary for a given
role, with a validity period (``desde`` / ``hasta``). The ``rol`` field
is stored as a plain string (not an enum FK) to allow tenants to define
custom roles without schema migrations.

Only one base salary per role should be active (vigente) at any point
in time for a given tenant, but this is enforced at the service layer,
not via DB constraint.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class SalarioBase(Base, TimeStampedMixin, TenantScopedMixin):
    """Base salary for a role with temporal validity.

    Attributes:
        rol: Role name as plain string (e.g. ``"PROFESOR"``, ``"TUTOR"``).
        monto: Monthly base amount in local currency.
        desde: Start date of validity.
        hasta: End date of validity (NULL = open-ended).
    """

    __tablename__ = "salario_base"

    rol: Mapped[str] = mapped_column(String(50), nullable=False)
    monto: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    desde: Mapped[date] = mapped_column(Date, nullable=False)
    hasta: Mapped[date | None] = mapped_column(Date, nullable=True, default=None)

    def __repr__(self) -> str:
        return (
            f"<SalarioBase id={self.id} rol='{self.rol}' "
            f"monto={self.monto} desde={self.desde}>"
        )

"""Liquidacion ORM model — monthly payroll settlement per docente.

A ``Liquidacion`` represents the calculated monthly settlement for one
docente in one cohorte for one period. It stores denormalized amounts
(monto_base, monto_plus, total) as computed at calculation time, making
it immune to subsequent changes in the salary grid.

Lifecycle:
    ``ABIERTA`` → ``CERRADA`` (transition via LiquidacionService.cerrar()).
    Once closed, a liquidacion is immutable (enforced at service layer).

Facturantes (docentes who issue invoices) have ``excluido_por_factura=True``
and ``total=0`` — their payment is managed via Factura, not Liquidacion.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, Date, Enum as SAEnum, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoLiquidacion, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Liquidacion(Base, TimeStampedMixin, TenantScopedMixin):
    """Monthly payroll settlement for a docente in a cohorte.

    Attributes:
        cohorte_id: FK → cohorte.id — the cohort this settlement belongs to.
        periodo: Period identifier e.g. ``"2026-06"`` (YYYY-MM format).
        usuario_id: FK → user.id — the docente being settled.
        rol: Role used for the calculation (plain string, denormalized).
        comisiones: JSONB list of comision identifiers that generated plus.
        monto_base: Base salary amount (denormalized at calculation time).
        monto_plus: Total plus amount from all comisiones.
        total: monto_base + monto_plus.
        es_nexo: Whether this docente is a NEXO role (special KPI grouping).
        excluido_por_factura: If True, total is 0 — payment via Factura.
        estado: Current lifecycle state — ``ABIERTA`` or ``CERRADA``.
    """

    __tablename__ = "liquidacion"

    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cohorte.id", ondelete="RESTRICT"),
        nullable=False,
    )
    periodo: Mapped[str] = mapped_column(String(7), nullable=False)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
    )
    rol: Mapped[str] = mapped_column(String(50), nullable=False)
    comisiones: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list,
    )
    monto_base: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    monto_plus: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    total: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    es_nexo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    excluido_por_factura: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
    )
    estado: Mapped[EstadoLiquidacion] = mapped_column(
        SAEnum(
            EstadoLiquidacion,
            name="estado_liquidacion",
            create_constraint=True,
            values_callable=enum_value,
        ),
        default=EstadoLiquidacion.ABIERTA,
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Liquidacion id={self.id} periodo='{self.periodo}' "
            f"usuario_id={self.usuario_id} total={self.total} "
            f"estado={self.estado.value}>"
        )

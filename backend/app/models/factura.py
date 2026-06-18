"""Factura ORM model — invoice records for facturante (monotributista) docentes.

A ``Factura`` represents an invoice submitted by a docente who issues
invoices (facturantes) instead of receiving a direct payroll settlement.
Facturas are NOT linked to specific materias/comisiones; they are global
per docente per period. Conciliation between facturas and liquidaciones
is handled manually by FINANZAS.

Lifecycle:
    ``PENDIENTE`` → ``ABONADA`` (transition via FacturaService).
    No reverse transition is allowed.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Numeric,
    String,
    Text,
    TIMESTAMP,
    Enum as SAEnum,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoFactura, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Factura(Base, TimeStampedMixin, TenantScopedMixin):
    """Invoice record for a facturante docente.

    Attributes:
        usuario_id: FK → user.id — the docente who issued the invoice.
        periodo: Period identifier e.g. ``"2026-06"`` (YYYY-MM format).
        detalle: Free-text description of the invoice.
        referencia_archivo: Optional filename or reference to uploaded file.
        tamano_kb: Optional file size in kilobytes.
        estado: Current state — ``PENDIENTE`` or ``ABONADA``.
        cargada_at: Timestamp when the invoice was registered.
        abonada_at: Timestamp when the invoice was paid (NULL if pending).
    """

    __tablename__ = "factura"

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
    )
    periodo: Mapped[str] = mapped_column(String(7), nullable=False)
    detalle: Mapped[str] = mapped_column(Text, nullable=False)
    referencia_archivo: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
    )
    tamano_kb: Mapped[float | None] = mapped_column(
        Numeric(10, 2), nullable=True, default=None,
    )
    estado: Mapped[EstadoFactura] = mapped_column(
        SAEnum(
            EstadoFactura,
            name="estado_factura",
            create_constraint=True,
            values_callable=enum_value,
        ),
        default=EstadoFactura.PENDIENTE,
        nullable=False,
    )
    cargada_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    abonada_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None,
    )

    def __repr__(self) -> str:
        return (
            f"<Factura id={self.id} periodo='{self.periodo}' "
            f"usuario_id={self.usuario_id} estado={self.estado.value}>"
        )

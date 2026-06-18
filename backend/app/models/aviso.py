"""Aviso and AcknowledgmentAviso ORM models — internal notice board.

``Aviso`` represents a notice published on the internal notice board.
Notices are tenant-scoped, support soft-delete, and may optionally
require acknowledgment (confirmation of reading) from users.

``AcknowledgmentAviso`` records a user's confirmation of having read
a notice. It is append-only and does NOT inherit ``TenantScopedMixin``
— the tenant is derived from the parent ``Aviso``.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import AlcanceAviso, SeveridadAviso, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class Aviso(Base, TimeStampedMixin, TenantScopedMixin):
    """A published notice on the internal notice board.

    Attributes:
        alcance: Visibility scope (Global, PorMateria, PorCohorte, PorRol).
        materia_id: FK → materia.id — required when alcance = PorMateria.
        cohorte_id: FK → cohorte.id — required when alcance = PorCohorte.
        rol_destino: Comma-separated role names for PorRol scope; NULL = all roles.
        severidad: Severity level (Info, Advertencia, Critico).
        titulo: Notice title (max 300 chars).
        cuerpo: Rich text body content.
        inicio_en: Timestamp from which the notice is visible.
        fin_en: Optional timestamp until which the notice is visible.
        orden: Presentation priority (lower = higher).
        activo: Manually toggle visibility without soft-delete.
        publicado_por: FK → user.id — who published the notice.
        requiere_ack: Whether the notice requires acknowledgment.
    """

    __tablename__ = "aviso"

    alcance: Mapped[AlcanceAviso] = mapped_column(
        SAEnum(AlcanceAviso, name="alcance_aviso", create_constraint=True, values_callable=enum_value),
        nullable=False,
    )
    materia_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materia.id"), nullable=True,
    )
    cohorte_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cohorte.id"), nullable=True,
    )
    rol_destino: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None,
    )
    severidad: Mapped[SeveridadAviso] = mapped_column(
        SAEnum(SeveridadAviso, name="severidad_aviso", create_constraint=True, values_callable=enum_value),
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(
        String(300), nullable=False,
    )
    cuerpo: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    inicio_en: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False,
    )
    fin_en: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None,
    )
    orden: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"),
    )
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"),
    )
    publicado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    requiere_ack: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"),
    )

    def __repr__(self) -> str:
        return (
            f"<Aviso id={self.id} alcance={self.alcance.value} "
            f"severidad={self.severidad.value} titulo={self.titulo!r}>"
        )


class AcknowledgmentAviso(Base, TimeStampedMixin):
    """Records a user's confirmation of having read a notice.

    This model does NOT inherit ``TenantScopedMixin`` — the tenant is
    derived from the parent ``Aviso`` via the ``aviso_id`` FK.

    Attributes:
        aviso_id: FK → aviso.id — the acknowledged notice.
        usuario_id: FK → user.id — the user who confirmed.
        confirmado_at: Timestamp of confirmation.
    """

    __tablename__ = "acknowledgment_aviso"
    __table_args__ = (
        UniqueConstraint(
            "aviso_id", "usuario_id",
            name="uq_acknowledgment_aviso_aviso_usuario",
        ),
    )

    aviso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("aviso.id"), nullable=False,
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    confirmado_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<AcknowledgmentAviso aviso_id={self.aviso_id} "
            f"usuario_id={self.usuario_id}>"
        )

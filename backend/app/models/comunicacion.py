"""Comunicacion ORM model — tracked communication dispatch.

Each ``Comunicacion`` represents a single message sent (or to be sent)
to a student. Messages are grouped in batches via ``lote_id`` and follow
a strict state machine.

``EstadoComunicacion`` is defined in ``app.models.enums``.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import TIMESTAMP, Enum as SAEnum, ForeignKey, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoComunicacion, enum_value
from app.models.mixins import TenantScopedMixin, TimeStampedMixin

# ── Valid state transitions ──────────────────────────────────────────────────

_VALID_TRANSITIONS: dict[EstadoComunicacion, set[EstadoComunicacion]] = {
    EstadoComunicacion.PENDIENTE: {EstadoComunicacion.ENVIANDO, EstadoComunicacion.CANCELADO},
    EstadoComunicacion.ENVIANDO: {EstadoComunicacion.ENVIADO, EstadoComunicacion.ERROR},
    # Terminal states: no outgoing transitions
    EstadoComunicacion.ENVIADO: set(),
    EstadoComunicacion.ERROR: set(),
    EstadoComunicacion.CANCELADO: set(),
}


class Comunicacion(Base, TimeStampedMixin, TenantScopedMixin):
    """A tracked communication dispatch record.

    Attributes:
        enviado_por: FK → user.id — who initiated the send.
        lote_id: UUID grouping batch sends from the same operation.
        materia_id: FK → materia.id — academic context (nullable).
        destinatario: Encrypted email (AES-256 via Fernet).
        asunto: Already-substituted subject line (no templates).
        cuerpo: Already-substituted body text.
        estado: Current state in the dispatch state machine.
        error_msg: Error description if estado == Error.
        enviado_at: Timestamp of successful send.
        aprobado_por: FK → user.id — who approved this communication.
        template_vars: JSONB with original template variables (audit trail).
    """

    __tablename__ = "comunicacion"

    enviado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    lote_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True,
    )
    materia_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materia.id"), nullable=True,
    )
    destinatario: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="Encrypted email (AES-256 via Fernet)",
    )
    asunto: Mapped[str] = mapped_column(
        String(500), nullable=False,
    )
    cuerpo: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    estado: Mapped[EstadoComunicacion] = mapped_column(
        SAEnum(
            EstadoComunicacion,
            name="estado_comunicacion",
            create_constraint=True,
            values_callable=enum_value,
        ),
        default=EstadoComunicacion.PENDIENTE,
        nullable=False,
        index=True,
    )
    error_msg: Mapped[str | None] = mapped_column(
        Text, nullable=True, default=None,
    )
    enviado_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True, default=None,
    )
    aprobado_por: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, default=None,
    )
    template_vars: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=None,
    )

    def __init__(self, **kwargs: object) -> None:
        """Set Python-level default for ``estado``."""
        kwargs.setdefault("estado", EstadoComunicacion.PENDIENTE)
        super().__init__(**kwargs)

    def transicionar_estado(self, nuevo_estado: EstadoComunicacion) -> None:
        """Transition the communication to *nuevo_estado*.

        Validates against ``_VALID_TRANSITIONS``. Raises ``ValueError``
        if the transition is not allowed.

        Args:
            nuevo_estado: The target state.

        Raises:
            ValueError: If the transition is invalid.
        """
        permitidos = _VALID_TRANSITIONS.get(self.estado, set())
        if nuevo_estado not in permitidos:
            current = self.estado.value if self.estado else "None"
            raise ValueError(
                f"No se puede transicionar de {current} a "
                f"{nuevo_estado.value}",
            )
        self.estado = nuevo_estado

    def __repr__(self) -> str:
        return (
            f"<Comunicacion id={self.id} estado={self.estado.value} "
            f"lote_id={self.lote_id}>"
        )

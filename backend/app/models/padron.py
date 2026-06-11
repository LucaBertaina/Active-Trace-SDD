"""Padron ORM models — versioned student roster with tenant isolation.

``VersionPadron`` — a snapshot of enrolled students for a (materia, cohorte)
pair at a point in time. A new version is created on each manual import or
Moodle sync. At most one version can be active per (materia, cohorte).

``EntradaPadron`` — individual student entry within a version. The email is
encrypted at rest (AES-256 via Fernet) and an ``email_hash`` (SHA-256) enables
lookup for matching existing ``Usuario`` records.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import TIMESTAMP, Boolean, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TenantScopedMixin, TimeStampedMixin


class VersionPadron(Base, TimeStampedMixin, TenantScopedMixin):
    """A complete snapshot of the student roster for a (materia, cohorte).

    Attributes:
        materia_id: FK → materia.id — the subject.
        cohorte_id: FK → cohorte.id — the cohort.
        activa: Whether this is the currently active version.
        cargado_por: FK → user.id — who imported/synced this version.
        cargado_at: Timestamp of when the version was created.
    """

    __tablename__ = "version_padron"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "materia_id", "cohorte_id", "id",
            name="uq_version_padron_tenant_materia_cohorte_id",
        ),
    )

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materia.id"), nullable=False,
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cohorte.id"), nullable=False,
    )
    activa: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
    )
    cargado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=False,
    )
    cargado_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return (
            f"<VersionPadron id={self.id} materia_id={self.materia_id} "
            f"cohorte_id={self.cohorte_id} activa={self.activa}>"
        )


class EntradaPadron(Base, TimeStampedMixin, TenantScopedMixin):
    """An individual student entry within a VersionPadron.

    Attributes:
        version_id: FK → version_padron.id — parent version.
        usuario_id: FK → user.id (nullable) — linked system user, if known.
        legajo: Student's enrollment / file number (``matrícula``).
        nombre: Student's first name(s).
        apellidos: Student's last name(s).
        email: Encrypted email (AES-256 via Fernet).
        email_hash: SHA-256 of the normalized email for lookups.
        dni: Optional national ID document number.
        comision: Optional commission/group identifier.
        regional: Optional regional/department identifier.
    """

    __tablename__ = "entrada_padron"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "version_id", "id",
            name="uq_entrada_padron_tenant_version_id",
        ),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("version_padron.id", ondelete="CASCADE"),
        nullable=False,
    )
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id"), nullable=True, default=None,
    )
    legajo: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None,
        comment="Student enrollment / file number (matrícula)",
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    email_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True,
    )
    dni: Mapped[str | None] = mapped_column(
        String(20), nullable=True, default=None,
        comment="National ID document number",
    )
    comision: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None,
    )
    regional: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None,
    )

    def __repr__(self) -> str:
        return (
            f"<EntradaPadron id={self.id} version_id={self.version_id} "
            f"nombre='{self.nombre}' email_hash={self.email_hash[:12]}...>"
        )

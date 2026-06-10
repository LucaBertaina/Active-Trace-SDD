"""User ORM model — identity, authentication, roles, and 2FA configuration.

Each ``User`` belongs to exactly one tenant (via ``TenantScopedMixin``).
Email is stored encrypted (Fernet AES-256) alongside a deterministic
SHA-256 hash used for lookups and unique constraint.
"""

from sqlalchemy import Boolean, Enum as SAEnum, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import EstadoUsuario
from app.models.mixins import TimeStampedMixin, TenantScopedMixin


class User(Base, TimeStampedMixin, TenantScopedMixin):
    """A user belonging to a tenant.

    Attributes:
        id: UUID primary key (via TimeStampedMixin).
        tenant_id: FK → tenant.id (via TenantScopedMixin).
        email: PII — encrypted at rest with Fernet AES-256.
        email_hash: SHA-256 deterministic hash for lookup.
            UNIQUE(tenant_id, email_hash).
        password_hash: Argon2id hash — NOT encrypted.
        nombre: Given name.
        apellidos: Family name / surnames.
        roles: JSONB array of role strings, e.g. ``["profesor"]``.
            .. deprecated:: C-07
               Use ``resolve_effective_permissions()`` with ``user_id`` instead.
        is_active: Soft-disable account without deletion.
            .. deprecated:: C-07
               Use ``estado`` instead.
        totp_secret: Encrypted TOTP seed (nullable).
        totp_enabled: Whether 2FA is enforced on login.
        dni: PII — encrypted at rest with Fernet AES-256.
        cuil: PII — encrypted at rest with Fernet AES-256.
        cbu: PII — encrypted at rest with Fernet AES-256.
        alias_cbu: PII — encrypted at rest with Fernet AES-256.
        banco: Bank name.
        regional: Regional/office location (nullable).
        legajo: Student/staff file number (nullable).
        legajo_profesional: Professional license number (nullable).
        facturador: Whether user is invoicing-enabled.
        estado: Business state — ``ACTIVO`` or ``INACTIVO``.
    """

    __tablename__ = "user"

    # ── Identity ──────────────────────────────────────────────────────────
    email: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="Encrypted email (Fernet AES-256)",
    )
    email_hash: Mapped[str] = mapped_column(
        String(64), nullable=False,
        comment="SHA-256 of lower(email) — used for lookup and unique constraint",
    )

    # ── Authentication ────────────────────────────────────────────────────
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="Argon2id hash — NOT encrypted",
    )

    # ── Personal info ─────────────────────────────────────────────────────
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False)

    # ── Roles & status ────────────────────────────────────────────────────
    roles: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, server_default="[]",
        comment="DEPRECATED C-07: use resolve_effective_permissions() with user_id",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true",
        comment="DEPRECATED C-07: use estado instead",
    )

    # ── 2FA ───────────────────────────────────────────────────────────────
    totp_secret: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
        comment="Fernet-encrypted TOTP secret (nullable)",
    )
    totp_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
    )

    # ── PII (Fernet AES-256 encrypted) ────────────────────────────────────
    dni: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
        comment="Encrypted DNI (Fernet AES-256)",
    )
    cuil: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
        comment="Encrypted CUIL (Fernet AES-256)",
    )
    cbu: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
        comment="Encrypted CBU (Fernet AES-256)",
    )
    alias_cbu: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None,
        comment="Encrypted alias CBU (Fernet AES-256)",
    )

    # ── Business info ─────────────────────────────────────────────────────
    banco: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None,
    )
    regional: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None,
    )
    legajo: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None,
    )
    legajo_profesional: Mapped[str | None] = mapped_column(
        String(50), nullable=True, default=None,
    )
    facturador: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
    )
    estado: Mapped[EstadoUsuario] = mapped_column(
        SAEnum(EstadoUsuario, name="estado_usuario", create_constraint=True),
        default=EstadoUsuario.ACTIVO,
        server_default="ACTIVO",
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "email_hash", name="uq_user_tenant_email_hash"),
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} tenant_id={self.tenant_id} email_hash={self.email_hash[:8]}...>"

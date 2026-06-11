"""Tenant ORM model — root entity of the multi-tenant hierarchy.

Every row in every table belongs to exactly one tenant.  The ``Tenant``
model itself is the root and does **not** carry a ``tenant_id`` (see
``TenantScopedMixin`` for child entities).
"""

from datetime import datetime

from sqlalchemy import Boolean, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimeStampedMixin


class Tenant(Base, TimeStampedMixin):
    """A tenant (institution / organisation) in the multi-tenant system.

    Attributes:
        name: Human-readable institution name (e.g. "UTN FRA").
        slug: Globally unique URL-friendly identifier (e.g. ``"utn-fra"``).
        settings: JSONB dictionary with tenant-specific configuration
            (language, branding, email templates, etc.).
        is_active: Whether this tenant is currently active.
    """

    __tablename__ = "tenant"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False,
    )
    settings: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true",
    )
    requiere_aprobacion_masiva: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
        comment="If True, mass communications require approval before dispatch",
    )

    def __repr__(self) -> str:
        return f"<Tenant id={self.id} slug='{self.slug}'>"

"""Rol ORM model — role catalog shared across all tenants.

Roles are global (no ``TenantScopedMixin``) because the role catalog
represents universal system functions — not per-institution configuration.
"""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimeStampedMixin


class Rol(Base, TimeStampedMixin):
    """A role in the authorization system.

    Attributes:
        nombre: Unique role name (uppercase, e.g. ``"ADMIN"``).
        descripcion: Human-readable description.
        is_active: Whether this role is currently active.
    """

    __tablename__ = "rol"

    nombre: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False,
    )
    descripcion: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true",
    )

    def __repr__(self) -> str:
        return f"<Rol id={self.id} nombre='{self.nombre}'>"

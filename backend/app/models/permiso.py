"""Permiso ORM model — granular permission definitions.

Permissions are global (no ``TenantScopedMixin``) because the capability
matrix is shared across all tenants. Each permission has a unique ``codigo``
in the format ``"modulo:accion"`` (e.g. ``"calificaciones:importar"``).
"""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimeStampedMixin


class Permiso(Base, TimeStampedMixin):
    """A granular permission in the authorization system.

    Attributes:
        codigo: Unique permission code ``"modulo:accion"`` (e.g. ``"calificaciones:importar"``).
        modulo: Module name (e.g. ``"calificaciones"``).
        accion: Action name (e.g. ``"importar"``).
        descripcion: Human-readable description.
        is_active: Whether this permission is currently active.
    """

    __tablename__ = "permiso"

    codigo: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False,
    )
    modulo: Mapped[str] = mapped_column(
        String(50), nullable=False,
    )
    accion: Mapped[str] = mapped_column(
        String(50), nullable=False,
    )
    descripcion: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true",
    )

    def __repr__(self) -> str:
        return f"<Permiso codigo='{self.codigo}'>"

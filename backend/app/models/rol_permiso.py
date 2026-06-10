"""RolPermiso ORM model — many-to-many assignment of permissions to roles.

Each row links one role to one permission with a specific ``alcance``
(``'propio'`` or ``'global'``). The pair ``(rol_id, permiso_id)`` is
unique — no duplicate assignments.
"""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimeStampedMixin


class RolPermiso(Base, TimeStampedMixin):
    """Assignment of a permission to a role with a specific scope.

    Attributes:
        rol_id: FK → rol.id.
        permiso_id: FK → permiso.id.
        alcance: Scope of the permission — ``'propio'`` (self-only) or
            ``'global'`` (applies to all). Defaults to ``'global'``.
    """

    __tablename__ = "rol_permiso"

    rol_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rol.id"), nullable=False,
    )
    permiso_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("permiso.id"), nullable=False,
    )
    alcance: Mapped[str] = mapped_column(
        String(10), nullable=False, default="global",
    )

    __table_args__ = (
        UniqueConstraint("rol_id", "permiso_id", name="uq_rol_permiso_pair"),
        CheckConstraint(
            "alcance IN ('propio', 'global')",
            name="ck_rol_permiso_alcance",
        ),
    )

    def __repr__(self) -> str:
        return f"<RolPermiso rol_id={self.rol_id} permiso_id={self.permiso_id} alcance='{self.alcance}'>"

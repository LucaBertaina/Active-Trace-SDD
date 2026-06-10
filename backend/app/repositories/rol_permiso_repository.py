"""RolPermisoRepository — access to role-permission assignments.

RolPermiso is a global model (no ``tenant_id``) so this repository does NOT
inherit from ``BaseRepository`` (which enforces tenant-scoped queries).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permiso import Permiso
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso


class RolPermisoRepository:
    """Repository for the global ``RolPermiso`` entity (no tenant scope)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_rol_id(self, rol_id: uuid.UUID) -> list[RolPermiso]:
        """Return all RolPermiso entries for a given role."""
        query = select(RolPermiso).where(
            RolPermiso.rol_id == rol_id,
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_by_permiso_id(self, permiso_id: uuid.UUID) -> list[RolPermiso]:
        """Return all RolPermiso entries for a given permission."""
        query = select(RolPermiso).where(
            RolPermiso.permiso_id == permiso_id,
        )
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def get_permisos_by_roles(
        self, role_names: list[str],
    ) -> list[tuple[str, str]]:
        """Resolve (codigo, alcance) pairs for a list of role names.

        Joins Rol → RolPermiso → Permiso, filtering by active roles and
        active permissions.  Returns a list of ``(codigo, alcance)`` tuples.

        Args:
            role_names: List of role names (e.g. ``["ADMIN", "PROFESOR"]``).

        Returns:
            List of ``(codigo, alcance)`` tuples for all matching permissions.
        """
        if not role_names:
            return []

        query = (
            select(Permiso.codigo, RolPermiso.alcance)
            .select_from(Rol)
            .join(RolPermiso, Rol.id == RolPermiso.rol_id)
            .join(Permiso, Permiso.id == RolPermiso.permiso_id)
            .where(
                Rol.nombre.in_(role_names),
                Rol.is_active.is_(True),
                Rol.deleted_at.is_(None),
                Permiso.is_active.is_(True),
                Permiso.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        return list(result.all())  # type: ignore[return-value]

    async def get_permisos_by_rol_ids(
        self, rol_ids: list[uuid.UUID],
    ) -> list[tuple[str, str]]:
        """Resolve (codigo, alcance) pairs for a list of role UUIDs.

        Joins RolPermiso → Permiso directly (no Rol table needed since
        we already have role IDs).  Returns a list of ``(codigo, alcance)``
        tuples.

        Args:
            rol_ids: List of role UUIDs.

        Returns:
            List of ``(codigo, alcance)`` tuples for all matching permissions.
        """
        if not rol_ids:
            return []

        query = (
            select(Permiso.codigo, RolPermiso.alcance)
            .select_from(RolPermiso)
            .join(Permiso, Permiso.id == RolPermiso.permiso_id)
            .where(
                RolPermiso.rol_id.in_(rol_ids),
                Permiso.is_active.is_(True),
                Permiso.deleted_at.is_(None),
            )
        )
        result = await self.session.execute(query)
        return list(result.all())  # type: ignore[return-value]

    async def get_permiso_alcance(
        self, permiso_codigo: str, rol_ids: list[uuid.UUID] | None = None,
    ) -> str | None:
        """Return the ``alcance`` of a permission for the given roles.

        Args:
            permiso_codigo: The permission code to look up.
            rol_ids: Optional list of role UUIDs to scope the query.
                     If None, returns the alcance from any active role.

        Returns:
            The alcance string (``"propio"`` or ``"global"``) or ``None``
            if the permission is not assigned to any of the given roles.
        """
        query = (
            select(RolPermiso.alcance)
            .select_from(RolPermiso)
            .join(Permiso, Permiso.id == RolPermiso.permiso_id)
            .where(
                Permiso.codigo == permiso_codigo,
                Permiso.is_active.is_(True),
                Permiso.deleted_at.is_(None),
            )
        )
        if rol_ids:
            query = query.where(RolPermiso.rol_id.in_(rol_ids))
        result = await self.session.execute(query)
        row = result.one_or_none()
        return row[0] if row else None

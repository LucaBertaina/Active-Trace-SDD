"""Tests for PermisoService — resolve_effective_permissions and check_permission.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Tests that interact with the database are marked ``@pytest.mark.requires_db``
and require a running PostgreSQL instance (see ``tests/conftest.py``).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

# Import models so Base.metadata registers their tables for DDL setup
from app.models.rol import Rol  # noqa: F401, E402
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_permiso(
    session,
    codigo: str,
    modulo: str,
    accion: str,
    descripcion: str,
) -> Permiso:
    """Helper to create and flush a Permiso instance."""
    p = Permiso(codigo=codigo, modulo=modulo, accion=accion, descripcion=descripcion)
    session.add(p)
    await session.flush()
    return p


# ══════════════════════════════════════════════════════════════════════════════
# 5.1 — resolve_effective_permissions RED
# ══════════════════════════════════════════════════════════════════════════════


class TestResolveEffectivePermissions:
    """Suite: resolve_effective_permissions — resolution of effective permissions."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_single_role_returns_its_permissions(self, test_session):
        """GIVEN a single role with permissions
        WHEN resolve_effective_permissions is called with that role name
        THEN the set of permission codigos is returned."""
        from app.services.permiso_service import resolve_effective_permissions

        # Create role
        admin = Rol(nombre="ADMIN", descripcion="Administrador")
        test_session.add(admin)
        await test_session.flush()

        # Create permissions
        p1 = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        p2 = await _seed_permiso(test_session, "evaluaciones:reservar", "evaluaciones", "reservar", "Reservar")
        p3 = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar")

        # Assign permissions to ADMIN role
        test_session.add_all([
            RolPermiso(rol_id=admin.id, permiso_id=p1.id, alcance="global"),
            RolPermiso(rol_id=admin.id, permiso_id=p2.id, alcance="global"),
            RolPermiso(rol_id=admin.id, permiso_id=p3.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, ["ADMIN"], request)
        assert result == {"estado:ver", "evaluaciones:reservar", "avisos:confirmar"}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_multiple_roles_returns_union(self, test_session):
        """GIVEN multiple roles with different permissions
        WHEN resolve_effective_permissions is called with multiple role names
        THEN the UNION of permissions from all roles is returned."""
        from app.services.permiso_service import resolve_effective_permissions

        admin = Rol(nombre="ADMIN", descripcion="Administrador")
        profe = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add_all([admin, profe])
        await test_session.flush()

        p_admin = await _seed_permiso(test_session, "tenant:configurar", "tenant", "configurar", "Configurar")
        p_profe = await _seed_permiso(test_session, "calificaciones:importar", "calificaciones", "importar", "Importar")
        p_shared = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar")

        test_session.add_all([
            RolPermiso(rol_id=admin.id, permiso_id=p_admin.id, alcance="global"),
            RolPermiso(rol_id=profe.id, permiso_id=p_profe.id, alcance="propio"),
            RolPermiso(rol_id=admin.id, permiso_id=p_shared.id, alcance="global"),
            RolPermiso(rol_id=profe.id, permiso_id=p_shared.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, ["ADMIN", "PROFESOR"], request)
        assert result == {"tenant:configurar", "calificaciones:importar", "avisos:confirmar"}

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_empty_roles_returns_empty_set(self, test_session):
        """GIVEN an empty list of role names
        WHEN resolve_effective_permissions is called with roles=[]
        THEN an empty set is returned."""
        from app.services.permiso_service import resolve_effective_permissions

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, [], request)
        assert result == set()

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_inactive_role_excluded_from_resolution(self, test_session):
        """GIVEN an inactive role with permissions
        WHEN resolve_effective_permissions is called with that role name
        THEN its permissions are NOT included in the result."""
        from app.services.permiso_service import resolve_effective_permissions

        active_rol = Rol(nombre="ACTIVO", descripcion="Rol activo")
        inactive_rol = Rol(nombre="INACTIVO", descripcion="Rol inactivo", is_active=False)
        test_session.add_all([active_rol, inactive_rol])
        await test_session.flush()

        p = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        test_session.add_all([
            RolPermiso(rol_id=active_rol.id, permiso_id=p.id, alcance="global"),
            RolPermiso(rol_id=inactive_rol.id, permiso_id=p.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        # Calling with only the inactive role — should return empty
        result = await resolve_effective_permissions(test_session, ["INACTIVO"], request)
        assert result == set()


# ══════════════════════════════════════════════════════════════════════════════
# 5.5 — TRIANGULATE: caching behavior
# ══════════════════════════════════════════════════════════════════════════════


class TestResolveEffectivePermissionsCaching:
    """Suite: caching behavior of resolve_effective_permissions."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_cached_vs_uncached_returns_same_result(self, test_session):
        """GIVEN a request with cached and uncached calls
        WHEN resolve_effective_permissions is called twice
        THEN both calls return the same set of permissions."""
        from app.services.permiso_service import resolve_effective_permissions

        admin = Rol(nombre="ADMIN", descripcion="Administrador")
        test_session.add(admin)
        await test_session.flush()
        p1 = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        p2 = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar")
        test_session.add_all([
            RolPermiso(rol_id=admin.id, permiso_id=p1.id, alcance="global"),
            RolPermiso(rol_id=admin.id, permiso_id=p2.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()

        # First call — uncached, hits DB
        result1 = await resolve_effective_permissions(test_session, ["ADMIN"], request)
        # Second call — cached in request.state.permisos
        result2 = await resolve_effective_permissions(test_session, ["ADMIN"], request)

        assert result1 == {"estado:ver", "avisos:confirmar"}
        assert result2 == result1
        # Verify the cache is set
        assert request.state.permisos == result1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_request_without_state_does_not_cache(self, test_session):
        """GIVEN no request object is passed
        WHEN resolve_effective_permissions is called
        THEN it still returns the correct permissions (no caching)."""
        from app.services.permiso_service import resolve_effective_permissions

        admin = Rol(nombre="ADMIN", descripcion="Administrador")
        test_session.add(admin)
        await test_session.flush()
        p = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        test_session.add(RolPermiso(rol_id=admin.id, permiso_id=p.id, alcance="global"))
        await test_session.flush()

        # No request object passed
        result = await resolve_effective_permissions(test_session, ["ADMIN"])
        assert result == {"estado:ver"}


# ══════════════════════════════════════════════════════════════════════════════
# 5.6 — TRIANGULATE: alcance is NOT enforced
# ══════════════════════════════════════════════════════════════════════════════


class TestResolveAlcanceNotEnforced:
    """Suite: alcance is NOT enforced in C-04 — all permissions are returned."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_propio_permissions_returned_normally(self, test_session):
        """GIVEN a role with permisos that have alcance='propio'
        WHEN resolve_effective_permissions is called
        THEN those permissions are included in the result (alcance ignored)."""
        from app.services.permiso_service import resolve_effective_permissions

        profe = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(profe)
        await test_session.flush()
        p = await _seed_permiso(test_session, "calificaciones:importar", "calificaciones", "importar", "Importar")
        test_session.add(RolPermiso(rol_id=profe.id, permiso_id=p.id, alcance="propio"))
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, ["PROFESOR"], request)
        assert "calificaciones:importar" in result
        assert len(result) == 1

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_mixed_alcance_returns_all(self, test_session):
        """GIVEN a role with both propio and global permissions
        WHEN resolve_effective_permissions is called
        THEN both tipos are included in the result."""
        from app.services.permiso_service import resolve_effective_permissions

        profe = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add(profe)
        await test_session.flush()
        p1 = await _seed_permiso(test_session, "calificaciones:importar", "calificaciones", "importar", "Importar")
        p2 = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar")
        test_session.add_all([
            RolPermiso(rol_id=profe.id, permiso_id=p1.id, alcance="propio"),
            RolPermiso(rol_id=profe.id, permiso_id=p2.id, alcance="global"),
        ])
        await test_session.flush()

        request = MagicMock()
        request.state = SimpleNamespace()
        result = await resolve_effective_permissions(test_session, ["PROFESOR"], request)
        assert result == {"calificaciones:importar", "avisos:confirmar"}
        assert len(result) == 2


# ══════════════════════════════════════════════════════════════════════════════
# 5.3 — check_permission RED
# ══════════════════════════════════════════════════════════════════════════════


class TestCheckPermission:
    """Suite: check_permission — membership check for permission codes."""

    def test_permission_exists_returns_true(self):
        """GIVEN a set containing the permission
        WHEN check_permission is called with that permission
        THEN True is returned."""
        from app.services.permiso_service import check_permission

        permisos = {"calificaciones:importar", "avisos:confirmar"}
        result = check_permission("calificaciones:importar", permisos)
        assert result is True

    def test_permission_missing_returns_false(self):
        """GIVEN a set NOT containing the permission
        WHEN check_permission is called with that permission
        THEN False is returned."""
        from app.services.permiso_service import check_permission

        permisos = {"avisos:confirmar"}
        result = check_permission("calificaciones:importar", permisos)
        assert result is False

    def test_empty_set_returns_false(self):
        """GIVEN an empty set
        WHEN check_permission is called
        THEN False is returned."""
        from app.services.permiso_service import check_permission

        result = check_permission("calificaciones:importar", set())
        assert result is False

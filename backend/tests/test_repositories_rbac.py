"""Tests for RBAC repositories — RolRepository, PermisoRepository, RolPermisoRepository.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.

Tests that interact with the database are marked ``@pytest.mark.requires_db``
and require a running PostgreSQL instance (see ``tests/conftest.py``).
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

# Import models so Base.metadata registers their tables for DDL setup
from app.models.rol import Rol  # noqa: F401, E402
from app.models.permiso import Permiso  # noqa: F401, E402
from app.models.rol_permiso import RolPermiso  # noqa: F401, E402


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


async def _seed_permiso(
    session: AsyncSession,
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
# 3.1 — RolRepository RED
# ══════════════════════════════════════════════════════════════════════════════


class TestRolRepository:
    """Suite: RolRepository — access to global role catalog."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_all_returns_roles(self, test_session: AsyncSession):
        """GIVEN multiple roles exist
        WHEN get_all() is called
        THEN all active roles are returned."""
        from app.repositories.rol_repository import RolRepository

        repo = RolRepository(test_session)
        admin = Rol(nombre="ADMIN", descripcion="Administrador")
        profe = Rol(nombre="PROFESOR", descripcion="Profesor")
        test_session.add_all([admin, profe])
        await test_session.flush()

        roles = await repo.get_all()
        nombres = {r.nombre for r in roles}
        assert "ADMIN" in nombres
        assert "PROFESOR" in nombres
        assert len(roles) >= 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_id_returns_role(self, test_session: AsyncSession):
        """GIVEN a role exists
        WHEN get_by_id(id) is called
        THEN the matching role is returned."""
        from app.repositories.rol_repository import RolRepository

        repo = RolRepository(test_session)
        rol = Rol(nombre="COORDINADOR", descripcion="Coordinador")
        test_session.add(rol)
        await test_session.flush()

        found = await repo.get_by_id(rol.id)
        assert found is not None
        assert found.nombre == "COORDINADOR"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_id_returns_none_for_missing(self, test_session: AsyncSession):
        """GIVEN no role with the given id
        WHEN get_by_id(id) is called
        THEN None is returned."""
        from app.repositories.rol_repository import RolRepository

        repo = RolRepository(test_session)
        missing_id = uuid.uuid4()
        found = await repo.get_by_id(missing_id)
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_nombre_returns_role(self, test_session: AsyncSession):
        """GIVEN a role with nombre 'ADMIN'
        WHEN get_by_nombre('ADMIN') is called
        THEN the matching role is returned."""
        from app.repositories.rol_repository import RolRepository

        repo = RolRepository(test_session)
        rol = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(rol)
        await test_session.flush()

        found = await repo.get_by_nombre("ADMIN")
        assert found is not None
        assert found.nombre == "ADMIN"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_nombre_returns_none_for_missing(self, test_session: AsyncSession):
        """GIVEN no role with nombre 'NONEXISTENT'
        WHEN get_by_nombre('NONEXISTENT') is called
        THEN None is returned."""
        from app.repositories.rol_repository import RolRepository

        repo = RolRepository(test_session)
        found = await repo.get_by_nombre("NONEXISTENT")
        assert found is None


# ══════════════════════════════════════════════════════════════════════════════
# 3.3 — PermisoRepository RED
# ══════════════════════════════════════════════════════════════════════════════


class TestPermisoRepository:
    """Suite: PermisoRepository — access to global permission catalog."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_all_returns_permissions(self, test_session: AsyncSession):
        """GIVEN multiple permissions exist
        WHEN get_all() is called
        THEN all active permissions are returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        p1 = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        p2 = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar avisos")

        result = await repo.get_all()
        codigos = {p.codigo for p in result}
        assert "estado:ver" in codigos
        assert "avisos:confirmar" in codigos

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_all_filters_by_modulo(self, test_session: AsyncSession):
        """GIVEN permissions exist in different modules
        WHEN get_all(modulo='calificaciones') is called
        THEN only permissions in that module are returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        await _seed_permiso(test_session, "calificaciones:importar", "calificaciones", "importar", "Importar")
        await _seed_permiso(test_session, "calificaciones:ver", "calificaciones", "ver", "Ver")
        await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")

        result = await repo.get_all(modulo="calificaciones")
        assert len(result) == 2
        for p in result:
            assert p.modulo == "calificaciones"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_id_returns_permiso(self, test_session: AsyncSession):
        """GIVEN a permission exists
        WHEN get_by_id(id) is called
        THEN the matching permission is returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        p = await _seed_permiso(test_session, "tenant:configurar", "tenant", "configurar", "Configurar")

        found = await repo.get_by_id(p.id)
        assert found is not None
        assert found.codigo == "tenant:configurar"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_id_returns_none_for_missing(self, test_session: AsyncSession):
        """GIVEN no permission with the given id
        WHEN get_by_id(id) is called
        THEN None is returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        found = await repo.get_by_id(uuid.uuid4())
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_codigo_returns_permiso(self, test_session: AsyncSession):
        """GIVEN a permission with codigo 'usuarios:gestionar'
        WHEN get_by_codigo('usuarios:gestionar') is called
        THEN the matching permission is returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        await _seed_permiso(test_session, "usuarios:gestionar", "usuarios", "gestionar", "Gestionar")

        found = await repo.get_by_codigo("usuarios:gestionar")
        assert found is not None
        assert found.codigo == "usuarios:gestionar"

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_codigo_returns_none_for_missing(self, test_session: AsyncSession):
        """GIVEN no permission with codigo 'nonexistent'
        WHEN get_by_codigo('nonexistent') is called
        THEN None is returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        found = await repo.get_by_codigo("nonexistent")
        assert found is None

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_modulo_returns_permissions(self, test_session: AsyncSession):
        """GIVEN permissions exist in modulo 'auditoria'
        WHEN get_by_modulo('auditoria') is called
        THEN only permissions in that module are returned."""
        from app.repositories.permiso_repository import PermisoRepository

        repo = PermisoRepository(test_session)
        await _seed_permiso(test_session, "auditoria:ver", "auditoria", "ver", "Ver auditoria")
        await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")

        result = await repo.get_by_modulo("auditoria")
        assert len(result) == 1
        assert result[0].codigo == "auditoria:ver"


# ══════════════════════════════════════════════════════════════════════════════
# 3.5 — RolPermisoRepository RED
# ══════════════════════════════════════════════════════════════════════════════


class TestRolPermisoRepository:
    """Suite: RolPermisoRepository — access to role-permission assignments."""

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_rol_id_returns_assignments(self, test_session: AsyncSession):
        """GIVEN a role with assigned permissions
        WHEN get_by_rol_id(rol_id) is called
        THEN the matching RolPermiso entries are returned."""
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        repo = RolPermisoRepository(test_session)
        rol = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(rol)
        await test_session.flush()
        p1 = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        p2 = await _seed_permiso(test_session, "auditoria:ver", "auditoria", "ver", "Ver auditoria")
        test_session.add_all([
            RolPermiso(rol_id=rol.id, permiso_id=p1.id, alcance="global"),
            RolPermiso(rol_id=rol.id, permiso_id=p2.id, alcance="global"),
        ])
        await test_session.flush()

        result = await repo.get_by_rol_id(rol.id)
        assert len(result) == 2
        result_codigos = {rp.rol_id for rp in result}
        assert rol.id in result_codigos

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_by_permiso_id_returns_assignments(self, test_session: AsyncSession):
        """GIVEN a permission assigned to multiple roles
        WHEN get_by_permiso_id(permiso_id) is called
        THEN the matching RolPermiso entries are returned."""
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        repo = RolPermisoRepository(test_session)
        p = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        admin = Rol(nombre="ADMIN", descripcion="Admin")
        profe = Rol(nombre="PROFESOR", descripcion="Profe")
        test_session.add_all([admin, profe])
        await test_session.flush()
        test_session.add_all([
            RolPermiso(rol_id=admin.id, permiso_id=p.id, alcance="global"),
            RolPermiso(rol_id=profe.id, permiso_id=p.id, alcance="propio"),
        ])
        await test_session.flush()

        result = await repo.get_by_permiso_id(p.id)
        assert len(result) == 2

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_permisos_by_roles_returns_codigos(self, test_session: AsyncSession):
        """GIVEN multiple roles with assigned permissions
        WHEN get_permisos_by_roles(['ADMIN']) is called
        THEN list of (codigo, alcance) tuples is returned."""
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        repo = RolPermisoRepository(test_session)
        admin = Rol(nombre="ADMIN", descripcion="Admin")
        test_session.add(admin)
        await test_session.flush()
        p1 = await _seed_permiso(test_session, "estado:ver", "estado", "ver", "Ver estado")
        p2 = await _seed_permiso(test_session, "avisos:confirmar", "avisos", "confirmar", "Confirmar")
        test_session.add_all([
            RolPermiso(rol_id=admin.id, permiso_id=p1.id, alcance="global"),
            RolPermiso(rol_id=admin.id, permiso_id=p2.id, alcance="global"),
        ])
        await test_session.flush()

        result = await repo.get_permisos_by_roles(["ADMIN"])
        assert len(result) == 2
        codigos = {r[0] for r in result}
        assert "estado:ver" in codigos
        assert "avisos:confirmar" in codigos
        # Verify all alcance values are correct
        for codigo, alcance in result:
            assert alcance in ("propio", "global")

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_permisos_by_roles_multiple_roles(
        self, test_session: AsyncSession,
    ):
        """GIVEN permissions spread across multiple roles
        WHEN get_permisos_by_roles(['ADMIN', 'PROFESOR']) is called
        THEN union of permissions from both roles is returned."""
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        repo = RolPermisoRepository(test_session)
        admin = Rol(nombre="ADMIN", descripcion="Admin")
        profe = Rol(nombre="PROFESOR", descripcion="Profe")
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

        result = await repo.get_permisos_by_roles(["ADMIN", "PROFESOR"])
        codigos = {r[0] for r in result}
        assert "tenant:configurar" in codigos
        assert "calificaciones:importar" in codigos
        assert "avisos:confirmar" in codigos
        assert len(codigos) == 3

    @pytest.mark.requires_db
    @pytest.mark.asyncio
    async def test_get_permisos_by_roles_empty_list(self, test_session: AsyncSession):
        """GIVEN an empty list of role names
        WHEN get_permisos_by_roles([]) is called
        THEN an empty list is returned."""
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        repo = RolPermisoRepository(test_session)
        result = await repo.get_permisos_by_roles([])
        assert result == []

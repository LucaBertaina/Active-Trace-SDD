"""Tests for require_permission — FastAPI dependency guard.

Follows Strict TDD: RED → GREEN → TRIANGULATE → REFACTOR.
"""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.auth import CurrentUser


# ══════════════════════════════════════════════════════════════════════════════
# Shared helpers
# ══════════════════════════════════════════════════════════════════════════════


def _make_user(roles: list[str] | None = None) -> CurrentUser:
    """Create a CurrentUser for testing."""
    return CurrentUser(
        id=uuid.uuid4(),
        tenant_id=uuid.uuid4(),
        roles=roles or ["ALUMNO"],
        email="test@example.com",
        nombre="Test",
        apellidos="User",
    )


async def _mock_get_db():
    """Mock DB session dependency."""
    return AsyncMock(spec=AsyncSession)


# ══════════════════════════════════════════════════════════════════════════════
# 6.1 — require_permission RED
# ══════════════════════════════════════════════════════════════════════════════


class TestRequirePermission:
    """Suite: require_permission — FastAPI dependency guard."""

    @pytest.fixture
    def app(self):
        """Create a fresh test app per test."""
        return FastAPI()

    def test_user_with_permission_allows_handler(self, app):
        """GIVEN an authenticated user with the required permission
        WHEN the endpoint is called
        THEN 200 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = _make_user(roles=["ADMIN"])

        @app.get("/test-protected")
        async def protected_endpoint(
            _=Depends(require_permission("estado:ver")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = _mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"estado:ver"}
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-protected")

        assert response.status_code == 200
        assert response.json() == {"message": "ok"}
        app.dependency_overrides.clear()

    def test_user_without_permission_returns_403(self, app):
        """GIVEN an authenticated user WITHOUT the required permission
        WHEN the endpoint is called
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = _make_user(roles=["ALUMNO"])

        @app.get("/test-protected")
        async def protected_endpoint(
            _=Depends(require_permission("calificaciones:importar")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = _mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"estado:ver"}
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-protected")

        assert response.status_code == 403
        assert "Forbidden" in response.json()["detail"]
        app.dependency_overrides.clear()

    def test_unauthenticated_returns_401(self, app):
        """GIVEN no authentication token
        WHEN the endpoint is called
        THEN 401 is returned (from get_current_user before permission check)."""
        from app.core.dependencies import require_permission

        @app.get("/test-protected")
        async def protected_endpoint(
            _=Depends(require_permission("estado:ver")),
        ):
            return {"message": "ok"}

        # No auth header, no override — get_current_user will raise 401
        with TestClient(app) as client:
            response = client.get("/test-protected")

        assert response.status_code == 401


# ══════════════════════════════════════════════════════════════════════════════
# 6.3 — TRIANGULATE: multiple guards share one DB query
# ══════════════════════════════════════════════════════════════════════════════


class TestMultipleGuards:
    """Suite: multiple require_permission guards on same endpoint."""

    @pytest.fixture
    def app(self):
        return FastAPI()

    def test_multiple_guards_deny_if_missing_any(self, app):
        """GIVEN an endpoint with two permission guards
        WHEN the user has one but not the other
        THEN 403 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = _make_user(roles=["ADMIN"])

        @app.get("/test-dual-guard")
        async def dual_guard_endpoint(
            _a=Depends(require_permission("estado:ver")),
            _b=Depends(require_permission("liquidaciones:calcular")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = _mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            # User only has estado:ver, not liquidaciones:calcular
            mock_resolve.return_value = {"estado:ver"}
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-dual-guard")

        assert response.status_code == 403
        app.dependency_overrides.clear()

    def test_multiple_guards_allow_if_has_all(self, app):
        """GIVEN an endpoint with two permission guards
        WHEN the user has both permissions
        THEN 200 is returned."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = _make_user(roles=["ADMIN"])

        @app.get("/test-dual-guard")
        async def dual_guard_endpoint(
            _a=Depends(require_permission("estado:ver")),
            _b=Depends(require_permission("avisos:confirmar")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = _mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            mock_resolve.return_value = {"estado:ver", "avisos:confirmar"}
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-dual-guard")

        assert response.status_code == 200
        app.dependency_overrides.clear()


# ══════════════════════════════════════════════════════════════════════════════
# 6.4 — TRIANGULATE: no implicit superuser bypass
# ══════════════════════════════════════════════════════════════════════════════


class TestNoAdminBypass:
    """Suite: no implicit admin/superuser bypass for permissions."""

    @pytest.fixture
    def app(self):
        return FastAPI()

    def test_admin_without_permission_gets_403(self, app):
        """GIVEN a user with role ADMIN that does NOT have liquidaciones:calcular
        WHEN calling an endpoint requiring liquidaciones:calcular
        THEN 403 is returned (no implicit admin bypass)."""
        from app.core.dependencies import get_current_user, get_db, require_permission

        user = _make_user(roles=["ADMIN"])

        @app.get("/test-liquidaciones")
        async def liquidaciones_endpoint(
            _=Depends(require_permission("liquidaciones:calcular")),
        ):
            return {"message": "ok"}

        async def override_get_current_user():
            return user

        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_db] = _mock_get_db

        with (
            patch(
                "app.core.dependencies.resolve_effective_permissions",
                new_callable=AsyncMock,
            ) as mock_resolve,
            patch(
                "app.repositories.rol_permiso_repository.RolPermisoRepository.get_permiso_alcance",
                new_callable=AsyncMock,
            ) as mock_alcance,
        ):
            # ADMIN permissions (from seed matrix) — does NOT include liquidaciones:calcular
            mock_resolve.return_value = {
                "avisos:confirmar",
                "calificaciones:importar",
                "atrasados:ver",
                "correccion:detectar",
                "comunicacion:enviar",
                "comunicacion:aprobar",
                "encuentros:gestionar",
                "guardias:registrar",
                "tareas:gestionar",
                "avisos:publicar",
                "equipos:asignar",
                "estructura:gestionar",
                "usuarios:gestionar",
                "auditoria:ver",
                "tenant:configurar",
            }
            mock_alcance.return_value = "global"

            with TestClient(app) as client:
                response = client.get("/test-liquidaciones")

        assert response.status_code == 403
        app.dependency_overrides.clear()

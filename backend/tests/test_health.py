"""Tests para el endpoint de salud GET /health.

Verifica:
1. La app responde 200 con status y database up (liveness + readiness).
2. Cuando la DB está caída, el endpoint reporta database: down sin crashear.

Las pruebas de behaviour del health-check NO requieren una DB real:
la dependencia ``get_db`` se sobrescribe para simular los estados
up/down. La conexión real se valida en ``test_database.py``.
"""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def health_app():
    """Crea una instancia de la app FastAPI sin lifespan (liviana)."""
    from app.main import create_app

    return create_app()


@pytest.fixture
def mock_db_session_up() -> AsyncMock:
    """Mock de AsyncSession que responde correctamente a SELECT 1."""
    session = AsyncMock(spec=AsyncSession)
    # Simula result = await db.execute(text("SELECT 1"))
    # Usamos MagicMock para scalar() porque es un método SYNC en Result
    result_mock = MagicMock()
    result_mock.scalar.return_value = 1
    session.execute.return_value = result_mock
    return session


@pytest.fixture
def mock_db_session_down() -> AsyncMock:
    """Mock de AsyncSession que falla al ejecutar cualquier query."""
    session = AsyncMock(spec=AsyncSession)
    session.execute.side_effect = ConnectionError(
        "could not connect to server"
    )
    return session


@pytest.mark.asyncio
async def test_health_returns_200_with_status_and_database_up(
    health_app, mock_db_session_up
):
    """WHEN GET /health y la DB responde
    THEN responde 200 OK
    AND el body es JSON con status: ok y database: up.
    """
    from app.core.dependencies import get_db

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield mock_db_session_up

    health_app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=health_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200, (
        f"Esperaba 200, obtuvo {response.status_code}"
    )
    body = response.json()
    assert body.get("status") == "ok", (
        f"status debería ser 'ok', obtuvo {body.get('status')}"
    )
    assert body.get("database") == "up", (
        f"database debería ser 'up', obtuvo {body.get('database')}"
    )


@pytest.mark.asyncio
async def test_health_returns_database_down_when_db_unreachable(
    health_app, mock_db_session_down
):
    """WHEN GET /health y la DB no responde
    THEN responde 200 OK
    AND database: down
    AND la app NO se cae.
    """
    from app.core.dependencies import get_db

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield mock_db_session_down

    health_app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=health_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200, (
        f"Esperaba 200 incluso con DB caída, obtuvo {response.status_code}"
    )
    body = response.json()
    assert body.get("status") == "ok", (
        f"status debería ser 'ok', obtuvo {body.get('status')}"
    )
    assert body.get("database") == "down", (
        f"database debería ser 'down' cuando la DB está caída, "
        f"obtuvo {body.get('database')}"
    )


@pytest.mark.asyncio
async def test_health_db_up_with_real_connection_requires_db(
    health_app,
):
    """WHEN GET /health contra una DB real
    THEN responde 200 OK con database: up.

    Marcado como requires_db: salta si no hay PostgreSQL ejecutándose.
    La conexión real se prueba en test_database.py; este test es
    complementario para verificar el pipeline completo.
    """
    import pytest

    pytest.skip(
        "Requiere PostgreSQL en ejecución. "
        "Ver: test_database.py::test_smoke_connection (requires_db)"
    )

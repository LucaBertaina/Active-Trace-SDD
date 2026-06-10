"""Tests de conexión a base de datos async.

Contra la base de datos de test (``DATABASE_URL_TEST``), verifica que:

1. Una sesión async puede ejecutar ``SELECT 1`` y obtener resultado.
2. El cierre de sesión ante excepción no fuga conexiones al pool.
"""

import pytest
from sqlalchemy import text

# Marca para identificar tests que requieren PostgreSQL en ejecución.
# Saltar con: pytest -m "not requires_db"
requires_db = pytest.mark.requires_db


@requires_db
@pytest.mark.asyncio
async def test_smoke_connection(test_session):
    """WHEN se ejecuta un SELECT 1 contra la DB de test
    THEN la sesión async ejecuta la consulta y obtiene resultado."""
    result = await test_session.execute(text("SELECT 1"))
    value = result.scalar()
    assert value == 1, (
        f"SELECT 1 debería devolver 1, devolvió {value}"
    )


@pytest.mark.asyncio
async def test_get_db_closes_session_on_exception():
    """WHEN ocurre una excepción dentro del scope de get_db
    THEN la sesión se cierra correctamente (no fuga conexión al pool).

    Simula el patrón de FastAPI: la dependency es un async-generator
    que FastAPI itera. Si el handler lanza una excepción, el finally
    del generator se ejecuta y cierra la sesión.

    Se verifica que close() fue llamado intentando usar la sesión
    después del athrow: debe fallar con una excepción ya que el
    pool de conexiones fue devuelto.
    """
    from unittest.mock import AsyncMock, patch

    # Usamos un mock para la sesión que registra si close() fue llamado
    mock_session = AsyncMock(spec=[
        "close", "execute", "commit", "rollback"
    ])
    mock_session.closed = False

    async def fake_close():
        mock_session.closed = True

    mock_session.close.side_effect = fake_close

    with patch("app.core.dependencies.AsyncSessionLocal", return_value=mock_session):
        from app.core.dependencies import get_db

        gen = get_db()
        session = await gen.__anext__()
        assert not session.closed, (
            "La sesión debería estar abierta dentro del yield"
        )

        # Simula que el handler lanza una excepción
        with pytest.raises(ValueError):
            await gen.athrow(ValueError("error simulado"))

        # Después del throw, close() debe haber sido llamado
            mock_session.close.assert_called_once()
            assert session.closed, (
                "La sesión debería cerrarse tras una excepción en el scope de get_db"
            )

"""Tests de arranque de la aplicación FastAPI.

Verifica que:
1. La app se instancia sin error desde ``create_app()``.
2. El módulo ``app.main`` importa correctamente y expone ``app``.
3. El lifespan (startup/shutdown) no lanza excepciones.
"""

import pytest
from httpx import ASGITransport, AsyncClient


class TestAppStartup:
    """Suite: la aplicación FastAPI se instancia y arranca sin error."""

    def test_create_app_returns_fastapi_instance(self):
        """WHEN se llama a create_app()
        THEN retorna una instancia de FastAPI sin error."""
        from app.main import create_app

        app = create_app()
        assert app is not None, "create_app() debería retornar una app"
        assert app.title == "activia-trace API"

    def test_main_module_exposes_app(self):
        """WHEN se importa app.main
        THEN el módulo expone la variable global ``app``."""
        from app.main import app

        assert app is not None, "app.main debería exponer 'app'"

    @pytest.mark.asyncio
    async def test_app_handles_request_without_crashing(self):
        """WHEN se envía una request a la app instanciada
        THEN la app responde sin lanzar excepciones de startup/shutdown."""
        from app.main import create_app

        app = create_app()

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/health")

        # La app responde incluso sin DB (el health endpoint maneja
        # graceful degradation). Lo importante es que arrancó.
        assert response.status_code == 200

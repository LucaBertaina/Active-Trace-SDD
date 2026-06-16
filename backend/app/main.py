"""Bootstrap de la aplicación FastAPI para activia-trace.

Inicializa en orden:
1. Logging estructurado JSON.
2. Engine async de SQLAlchemy (creado al arrancar, dispose al parar).
3. OpenTelemetry (si está habilitado).
4. Routers (health, auth).
5. Rate limiting (slowapi).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.routers.asignaciones import (
    asignaciones_router,
    router as asignaciones_nested_router,
)
from app.api.v1.routers.audit_log import router as audit_log_router
from app.api.v1.routers.auditoria import auditoria_router
from app.api.v1.routers.avisos import router as avisos_router
from app.api.v1.routers.coloquios import router as coloquios_router
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.calificaciones import router as calificaciones_router, umbrales_router
from app.api.v1.routers.comunicaciones import router as comunicaciones_router
from app.api.v1.routers.encuentros import router as encuentros_router
from app.api.v1.routers.equipos import router as equipos_router
from app.api.v1.routers.estructura_academica import router as ea_router
from app.api.v1.routers.guardias import router as guardias_router
from app.api.v1.routers.health import router as health_router
from app.api.v1.routers.inbox import router as inbox_router
from app.api.v1.routers.perfil import router as perfil_router
from app.api.v1.routers.padron import router as padron_router
from app.api.v1.routers.roles import router as roles_router
from app.api.v1.routers.impersonacion import router as impersonacion_router
from app.api.v1.routers.analisis import router as analisis_router
from app.api.v1.routers.facturas import facturas_router
from app.api.v1.routers.liquidaciones import liquidaciones_router
from app.api.v1.routers.programas import programas_router
from app.api.v1.routers.salarios import salarios_router
from app.api.v1.routers.tareas import router as tareas_router
from app.api.v1.routers.usuarios import router as usuarios_router
from app.core.config import get_settings
from app.core.database import engine
from app.core.logging import setup_logging
from app.core.observability import setup_observability
from app.core.rate_limit import limiter

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Maneja los eventos de ciclo de vida de la aplicación.

    - **startup**: configura logging, OTel y verifica que el engine
      de la DB esté disponible.
    - **shutdown**: libera recursos del engine.
    """
    # ── Startup ────────────────────────────────────────────────
    setup_logging()
    setup_observability()

    logger.info(
        "activia-trace iniciado",
        extra={"extra_fields": {"version": "0.1.0"}},
    )

    yield

    # ── Shutdown ────────────────────────────────────────────────
    await engine.dispose()
    logger.info("activia-trace detenido — recursos liberados")


def create_app() -> FastAPI:
    """Factory de la aplicación FastAPI.

    Crea la instancia, configura middleware y registra los routers.
    Separada de ``app`` para facilitar tests (pueden crear apps
    aisladas con distintas configuraciones).
    """
    settings = get_settings()

    app = FastAPI(
        title="activia-trace API",
        description="Plataforma de gestión académica y trazabilidad multi-tenant",
        version="0.1.0",
        lifespan=lifespan,
    )

    # ── CORS ────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Rate limiting (slowapi) ─────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ── Routers ─────────────────────────────────────────────────
    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(roles_router, prefix="/api/v1")
    app.include_router(ea_router, prefix="/api/v1")
    app.include_router(usuarios_router, prefix="/api/v1")
    app.include_router(equipos_router, prefix="/api/v1")
    app.include_router(asignaciones_nested_router, prefix="/api/v1")
    app.include_router(asignaciones_router, prefix="/api/v1")
    app.include_router(impersonacion_router, prefix="/api/v1")
    app.include_router(padron_router, prefix="/api/v1")
    app.include_router(audit_log_router, prefix="/api/v1")
    app.include_router(auditoria_router, prefix="/api/v1")
    app.include_router(calificaciones_router, prefix="/api/v1")
    app.include_router(umbrales_router, prefix="/api/v1")
    app.include_router(analisis_router, prefix="/api/v1")
    app.include_router(comunicaciones_router, prefix="/api/v1")
    app.include_router(encuentros_router, prefix="/api/v1")
    app.include_router(guardias_router, prefix="/api/v1")
    app.include_router(avisos_router, prefix="/api/v1")
    app.include_router(tareas_router, prefix="/api/v1")
    app.include_router(coloquios_router, prefix="/api/v1")
    app.include_router(liquidaciones_router, prefix="/api/v1")
    app.include_router(facturas_router, prefix="/api/v1")
    app.include_router(salarios_router, prefix="/api/v1")
    app.include_router(programas_router, prefix="/api/v1")
    app.include_router(perfil_router, prefix="/api/v1")
    app.include_router(inbox_router, prefix="/api/v1")

    logger.info(
        "Routers registrados",
        extra={
            "extra_fields": {
                "routers": [
                    "health", "auth", "roles", "estructura_academica",
                    "usuarios", "asignaciones", "impersonacion",
                ],
            }
        },
    )

    return app


# Instancia global para ASGI servers (uvicorn)
app = create_app()

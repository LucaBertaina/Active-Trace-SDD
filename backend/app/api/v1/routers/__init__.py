"""API routers for activia-trace v1.

Every router in this package exposes endpoints grouped by domain aggregate.
Authentication and authorization are handled via FastAPI dependencies.
"""

from app.api.v1.routers.analisis import router as analisis_router
from app.api.v1.routers.asignaciones import (
    asignaciones_router,
    router as asignaciones_nested_router,
)
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.avisos import router as avisos_router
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
from app.api.v1.routers.programas import programas_router
from app.api.v1.routers.tareas import router as tareas_router
from app.api.v1.routers.usuarios import router as usuarios_router

__all__ = [
    "analisis_router",
    "asignaciones_nested_router",
    "asignaciones_router",
    "auth_router",
    "avisos_router",
    "calificaciones_router",
    "comunicaciones_router",
    "ea_router",
    "encuentros_router",
    "equipos_router",
    "guardias_router",
    "health_router",
    "inbox_router",
    "perfil_router",
    "padron_router",
    "programas_router",
    "roles_router",
    "tareas_router",
    "umbrales_router",
    "usuarios_router",
]

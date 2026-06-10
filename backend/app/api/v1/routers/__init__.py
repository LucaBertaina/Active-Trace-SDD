"""API routers for activia-trace v1.

Every router in this package exposes endpoints grouped by domain aggregate.
Authentication and authorization are handled via FastAPI dependencies.
"""

from app.api.v1.routers.asignaciones import (
    asignaciones_router,
    router as asignaciones_nested_router,
)
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.estructura_academica import router as ea_router
from app.api.v1.routers.health import router as health_router
from app.api.v1.routers.roles import router as roles_router
from app.api.v1.routers.usuarios import router as usuarios_router

__all__ = [
    "asignaciones_nested_router",
    "asignaciones_router",
    "auth_router",
    "ea_router",
    "health_router",
    "roles_router",
    "usuarios_router",
]

"""Permiso service — permission resolution and checking.

This module provides the core permission resolution logic:

- ``resolve_effective_permissions`` — resolves permission codes either from
  active assignments (new GAP-1 path via ``user_id``) or from legacy role
  names (deprecated fallback).
- ``check_permission`` — simple membership check of a permission code in a set.
"""

from __future__ import annotations

import uuid
import warnings
from collections.abc import Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.asignacion_repository import AsignacionRepository
from app.repositories.rol_permiso_repository import RolPermisoRepository

_DEPRECATION_MSG = (
    "resolve_effective_permissions() called without `user_id`. "
    "The `roles`-based resolution path is deprecated since C-07. "
    "Pass `user_id` to resolve permissions from active assignments instead."
)

_FALLBACK_MSG = (
    "Graceful fallback: user_id was provided but no active Asignaciones "
    "were found for this user. Falling back to legacy `roles` JSONB path. "
    "Create Asignacion records for this user to eliminate this warning. "
    "This fallback will be removed once all users have been migrated."
)


async def resolve_effective_permissions(
    db: AsyncSession,
    roles: list[str],
    request: Any | None = None,
    user_id: uuid.UUID | None = None,
) -> set[str]:
    """Resolve the set of effective permission codes for the current user.

    **New path (GAP-1)**: If ``user_id`` is provided, resolves permissions
    from the user's active assignments::

        Asignacion(active) → Rol → RolPermiso → Permiso

    **Legacy path (deprecated)**: If ``user_id`` is ``None``, falls back to
    resolving from ``roles`` (list of role names from ``CurrentUser.roles``
    JSONB).

    The result is cached in ``request.state.permisos`` for the duration
    of the request.

    Args:
        db: Async database session.
        roles: List of role names (from ``CurrentUser.roles``).
               .. deprecated:: C-07
                  Only used when ``user_id`` is ``None``.
        request: Optional FastAPI ``Request`` object for caching.
        user_id: Optional user UUID. If provided, permissions are resolved
                 from active assignments (GAP-1 path).

    Returns:
        A ``set[str]`` of unique permission codes (e.g.
        ``{"avisos:confirmar", "calificaciones:importar"}``).
    """
    # Check request.state.permisos cache first
    if request is not None and hasattr(request.state, "permisos"):
        return request.state.permisos

    if user_id is not None:
        # ── GAP-1 path: resolve from active assignments ──────────────
        asignacion_repo = AsignacionRepository(db)
        rol_permiso_repo = RolPermisoRepository(db)
        active = await asignacion_repo.get_active_by_usuario(user_id)
        rol_ids = list({a.rol_id for a in active})
        if not rol_ids:
            # ╔══════════════════════════════════════════════════════════╗
            # ║ Graceful fallback (transitional): no Asignaciones yet  ║
            # ║ → fall back to legacy roles JSONB                       ║
            # ║                                                         ║
            # ║ This handles existing users who have roles in the       ║
            # ║ legacy JSONB field but no Asignacion records yet.       ║
            # ║ REMOVE this fallback once ALL users have been migrated  ║
            # ║ to Asignaciones (tracked in C-07 graceful-fallback).    ║
            # ╚══════════════════════════════════════════════════════════╝
            warnings.warn(_FALLBACK_MSG, DeprecationWarning, stacklevel=2)
            if not roles:
                permisos = set()
            else:
                results = await rol_permiso_repo.get_permisos_by_roles(roles)
                permisos = {codigo for codigo, _ in results}
        else:
            results = await rol_permiso_repo.get_permisos_by_rol_ids(rol_ids)
            permisos = {codigo for codigo, _ in results}
    else:
        # ── Legacy path (deprecated) ─────────────────────────────────
        warnings.warn(_DEPRECATION_MSG, DeprecationWarning, stacklevel=2)
        if not roles:
            permisos = set()
        else:
            repo = RolPermisoRepository(db)
            results = await repo.get_permisos_by_roles(roles)
            permisos = {codigo for codigo, _ in results}

    # Cache in request.state so subsequent calls in the same request
    # avoid a second DB query
    if request is not None:
        request.state.permisos = permisos

    return permisos


def check_permission(
    permiso_codigo: str,
    permisos_efectivos: set[str],
) -> bool:
    """Check whether a permission code is present in the effective permissions set.

    This is a simple membership check — ``alcance`` is enforced by
    ``require_permission()`` (see C-07 GAP-2).

    Args:
        permiso_codigo: The permission code to check (e.g. ``"calificaciones:importar"``).
        permisos_efectivos: The set of effective permissions for the current user.

    Returns:
        ``True`` if the permission is present, ``False`` otherwise.
    """
    return permiso_codigo in permisos_efectivos


__all__ = [
    "resolve_effective_permissions",
    "check_permission",
]

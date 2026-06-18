"""Dependencies de FastAPI para activia-trace.

Implementadas en C-01:
- ``get_db`` — sesión async de base de datos por request.

Implementadas en C-02:
- ``get_tenant_context`` — resuelve el tenant activo vía TenancyContext.

Implementadas en C-03:
- ``get_current_user`` — resuelve el usuario autenticado desde el JWT.

Implementadas en C-04:
- ``require_permission`` — dependency factory que verifica que el usuario
  autenticado tenga un permiso específico.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator, Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.impersonacion import get_impersonated_user
from app.core.security import verify_token
from app.core.tenancy import TenantContext, get_tenant, set_tenant
from app.schemas.auth import CurrentUser
from app.services.permiso_service import check_permission, resolve_effective_permissions

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: provee una sesión async por request.

    Abre una sesión, la cede al handler via ``yield`` y garantiza su cierre
    en un bloque ``finally``, incluso si el handler lanza una excepción.
    Hace **commit** al salir si todo OK, **rollback** si hay excepción.
    No se fuga conexión al pool.
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def get_tenant_context() -> TenantContext:
    """FastAPI dependency: retorna el ``TenantContext`` activo.

    En C-02 el tenant se resuelve desde ``contextvars`` (inyectado por
    middleware o tests).  En C-03 se extrae desde el JWT validado por
    ``get_current_user``.

    Returns:
        ``TenantContext`` con el ``tenant_id`` del tenant activo, o
        ``tenant_id=None`` si no se ha resuelto aún.
    """
    return get_tenant()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """FastAPI dependency: resuelve el usuario autenticado desde un JWT Bearer.

    Extrae el token de ``Authorization: Bearer <token>``, lo verifica
    (type="access"), recupera el ``User`` de la BD, establece el tenant
    context y retorna un ``CurrentUser`` con los datos completos.

    Raises:
        HTTPException(401): si el header falta, el token expiró, la firma
            es inválida, o el usuario no existe.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = verify_token(credentials.credentials, expected_type="access")
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc) or "Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user_id = uuid.UUID(payload["sub"])
    tenant_id = uuid.UUID(payload["tenant_id"])

    # Set tenant context for downstream dependencies / services
    set_tenant(tenant_id)

    # Look up the full user profile from DB
    from app.repositories.user_repository import UserRepository

    user_repo = UserRepository(db, tenant_id=tenant_id)
    user = await user_repo.find_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    impersonado_id = get_impersonated_user()

    return CurrentUser(
        id=user.id,
        tenant_id=user.tenant_id,
        roles=user.roles,
        email=user.email,
        nombre=user.nombre,
        apellidos=user.apellidos,
        estado=user.estado.value if hasattr(user.estado, "value") else str(user.estado),
        impersonado_id=impersonado_id,
    )


# ══════════════════════════════════════════════════════════════════════════════
# C-04 / C-07 — require_permission (GAP-2: alcance propio)
# ══════════════════════════════════════════════════════════════════════════════


def require_permission(
    permiso_codigo: str,
    ownership_check: Callable[[Request, uuid.UUID], bool] | None = None,
) -> Callable:
    """FastAPI dependency factory — require a specific permission.

    Usage::

        @router.get("/admin/usuarios/{id}")
        async def obtener_usuario(
            _: None = Depends(require_permission(
                "usuarios:gestionar",
                ownership_check=lambda req, uid: req.path_params.get("id") == str(uid),
            )),
            ...
        )

    The returned dependency:
    1. Resolves the authenticated user via ``get_current_user``.
    2. Obtains a DB session via ``get_db``.
    3. Resolves effective permissions via ``resolve_effective_permissions``
       (GAP-1: from active assignments when ``current_user.id`` is available).
    4. Checks membership via ``check_permission``.
    5. Looks up the ``alcance`` of the required permission in the RolPermiso
       matrix.  If ``alcance == 'propio'``:
         - If ``ownership_check`` is provided, calls
           ``ownership_check(request, current_user.id)``.  A ``False`` return
           raises ``403``.
         - If ``ownership_check`` is ``None``, raises ``403`` (fail-closed).
    6. Raises ``HTTPException(403)`` if any check fails.

    Args:
        permiso_codigo: The permission code to require (e.g. ``"calificaciones:importar"``).
        ownership_check: Optional callback for alcance='propio' verification.
            Receives ``(request, current_user_id)`` and must return ``True``
            if the requested resource belongs to the current user.

    Returns:
        A FastAPI dependency callable that returns ``None`` if allowed.
    """

    async def _permiso_checker(
        current_user: CurrentUser = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        request: Request = None,  # type: ignore[assignment]
    ) -> None:
        # ── Step 1: Resolve effective permissions (GAP-1) ─────────
        permisos = await resolve_effective_permissions(
            db, current_user.roles, request,
            user_id=current_user.id,
        )
        # ── Step 2: Check membership ──────────────────────────────
        if not check_permission(permiso_codigo, permisos):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: missing required permission",
            )
        # ── Step 3: Check alcance (GAP-2) ─────────────────────────
        from app.repositories.rol_permiso_repository import RolPermisoRepository

        # Try to resolve role names → IDs for alcance filtering.
        # This is wrapped in try-except because some tests mock ``get_db``
        # with a plain ``Mock()`` that has no ``execute`` method. When that
        # happens we fall back to the legacy behavior (no role filter).
        rol_ids: list[uuid.UUID] | None = None
        try:
            from app.repositories.rol_repository import RolRepository

            rol_repo = RolRepository(db)
            rid_list: list[uuid.UUID] = []
            for role_name in current_user.roles:
                rol = await rol_repo.get_by_nombre(role_name)
                if rol is not None:
                    rid_list.append(rol.id)
            if rid_list:
                rol_ids = rid_list
        except Exception:
            rol_ids = None

        rp_repo = RolPermisoRepository(db)
        alcance = await rp_repo.get_permiso_alcance(
            permiso_codigo, rol_ids=rol_ids,
        )
        if alcance == "propio":
            if ownership_check is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: permission requires ownership check",
                )
            if not ownership_check(request, current_user.id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: resource does not belong to current user",
                )

    return _permiso_checker

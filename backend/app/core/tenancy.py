"""Async-safe multi-tenant context resolution.

Provides a ``TenantContext`` backed by ``contextvars`` so that each
asynchronous task (request, background job) can maintain its own tenant
identity without cross-contamination.

Usage:
    from app.core.tenancy import set_tenant, get_tenant

    # Inside middleware / dependency:
    set_tenant(some_tenant_id)
    current = get_tenant()  # → TenantContext(tenant_id=...)

For C-03 the tenant ID will be extracted from the validated JWT and
injected via middleware.  For now, ``set_tenant()`` is the primary
entry point used by tests and handlers.
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass
class TenantContext:
    """Holds the active tenant's identity for the current async context.

    Attributes:
        tenant_id: The UUID of the tenant this request belongs to,
            or ``None`` if no tenant has been resolved yet.
    """

    tenant_id: uuid.UUID | None = None


_tenant_context: ContextVar[TenantContext] = ContextVar(
    "_tenant_context", default=TenantContext()
)


def get_tenant() -> TenantContext:
    """Return the ``TenantContext`` for the current async context.

    Returns a ``TenantContext`` instance — never ``None``.  If no tenant
    has been set yet, ``tenant_id`` will be ``None``.
    """
    return _tenant_context.get()


def set_tenant(tenant_id: uuid.UUID) -> Token:
    """Set the active tenant ID for the current async context.

    Used by FastAPI middleware (C-03) and test fixtures.  Each async
    task (request, background job) gets its own context, so setting
    the tenant here is thread-safe and async-safe.

    Returns:
        A ``Token`` that can be used to reset the context variable
        to its previous value (e.g. ``_tenant_context.reset(token)``).
    """
    return _tenant_context.set(TenantContext(tenant_id=tenant_id))


__all__ = ["TenantContext", "get_tenant", "set_tenant"]

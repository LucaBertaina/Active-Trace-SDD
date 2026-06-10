"""Impersonation context — ``contextvars``-based session state.

The impersonation state lives in a ``ContextVar`` so that each async
request/task is isolated.  No data leaks between requests.

Usage::

    from app.core.impersonacion import (
        set_impersonated_user,
        get_impersonated_user,
        clear_impersonation,
    )

    # Start impersonation
    set_impersonated_user(target_user_id)

    # Check current state
    current = get_impersonated_user()

    # End impersonation
    clear_impersonation()
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar

_impersonated_user: ContextVar[uuid.UUID | None] = ContextVar(
    "_impersonated_user", default=None,
)


def set_impersonated_user(user_id: uuid.UUID) -> None:
    """Set the currently impersonated user for this request context.

    Args:
        user_id: UUID of the user being impersonated.
    """
    _impersonated_user.set(user_id)


def get_impersonated_user() -> uuid.UUID | None:
    """Return the UUID of the currently impersonated user, or ``None``."""
    return _impersonated_user.get()


def clear_impersonation() -> None:
    """Clear any active impersonation state for the current context."""
    _impersonated_user.set(None)

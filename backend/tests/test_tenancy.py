"""Tests for app.core.tenancy — async-safe tenant context resolution.

Tests verify that ``set_tenant()`` and ``get_tenant()`` work correctly
within a single async context, and that contexts are properly isolated
(as each ``contextvars.ContextVar`` is per-task).
"""

import asyncio
import uuid

import pytest

from app.core.tenancy import TenantContext, get_tenant, set_tenant


class TestTenancyContext:
    """Suite: contextvar-based tenant context."""

    def test_default_get_tenant_returns_context_with_no_tenant(self):
        """GIVEN no tenant has been set
        WHEN get_tenant() is called
        THEN a TenantContext is returned with tenant_id=None."""
        ctx = get_tenant()
        assert isinstance(ctx, TenantContext)
        assert ctx.tenant_id is None

    def test_set_tenant_stores_tenant_id(self):
        """GIVEN a tenant_id
        WHEN set_tenant(tenant_id) is called
        THEN get_tenant() returns a TenantContext with that tenant_id."""
        tenant_id = uuid.uuid4()
        set_tenant(tenant_id)
        ctx = get_tenant()
        assert ctx.tenant_id == tenant_id

    def test_set_tenant_overwrites_previous(self):
        """GIVEN a tenant has already been set
        WHEN set_tenant() is called with a different tenant_id
        THEN get_tenant() returns the new tenant_id."""
        set_tenant(uuid.uuid4())
        new_id = uuid.uuid4()
        set_tenant(new_id)
        assert get_tenant().tenant_id == new_id

    def test_set_tenant_returns_token(self):
        """GIVEN set_tenant() is called
        THEN it returns a Token that can reset to the previous value."""
        from contextvars import Token

        token = set_tenant(uuid.uuid4())
        assert isinstance(token, Token)

    @pytest.mark.asyncio
    async def test_async_context_isolation(self):
        """GIVEN two concurrent async tasks
        WHEN each sets a different tenant_id
        THEN each task sees its own tenant_id."""
        async def task_a() -> uuid.UUID:
            tid = uuid.uuid4()
            set_tenant(tid)
            await asyncio.sleep(0)
            ctx = get_tenant()
            return ctx.tenant_id  # type: ignore[return-value]

        async def task_b() -> uuid.UUID:
            tid = uuid.uuid4()
            set_tenant(tid)
            await asyncio.sleep(0)
            ctx = get_tenant()
            return ctx.tenant_id  # type: ignore[return-value]

        result_a, result_b = await asyncio.gather(task_a(), task_b())
        assert result_a != result_b, \
            "Each async task should have its own tenant context"

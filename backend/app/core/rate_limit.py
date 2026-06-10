"""Rate limiting configuration using slowapi.

Provides a shared ``Limiter`` instance that can be imported by both the
``main.py`` bootstrap (for app state registration) and individual routers
(for decorator application).

Usage in main.py::

    from app.core.rate_limit import limiter
    app.state.limiter = limiter
    app.add_exception_handler(429, _rate_limit_exceeded_handler)

Usage in a router::

    @router.post("/login")
    @limiter.limit("5/minute")
    async def login(request: Request, ...):
        ...
"""

import os

from slowapi import Limiter
from slowapi.util import get_remote_address

# Enable rate-limit response headers (X-RateLimit-Limit, X-RateLimit-Remaining, etc.)
os.environ.setdefault("RATELIMIT_HEADERS_ENABLED", "1")

limiter = Limiter(key_func=get_remote_address)

__all__ = ["limiter"]

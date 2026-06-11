"""Moodle Web Services client — async HTTP client for Moodle WS API.

Provides the ``MoodleClient`` class that encapsulates authentication,
request/response handling, error mapping, and retry logic for all
calls to a Moodle instance via its Web Services REST API.

Usage::

    from app.integrations.moodle_ws import MoodleClient

    client = MoodleClient(tenant_id=...)
    users = await client.get_enrolled_users(course_id=42)

Error handling:

    - ``MoodleWSConfigError`` — tenant has no Moodle credentials configured.
    - ``MoodleWSRetry`` — transient network error (timeout, connection).
    - ``MoodleWSAuth`` — authentication failure (bad token, HTTP 401/403).
    - ``MoodleWSError`` — Moodle server error (HTTP 5xx).
    - ``MoodleWSFault`` — Moodle returned an error in the response body.
"""

from __future__ import annotations

import asyncio
import functools
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════════
# Exception hierarchy
# ══════════════════════════════════════════════════════════════════════════════


class MoodleWSError(Exception):
    """Base exception for all Moodle WS errors."""


class MoodleWSConfigError(MoodleWSError):
    """Raised when tenant Moodle credentials are missing or empty."""


class MoodleWSRetry(MoodleWSError):
    """Raised on transient network errors (timeout, connection refused)."""


class MoodleWSAuth(MoodleWSError):
    """Raised when Moodle returns HTTP 401/403 (bad token)."""


class MoodleWSFault(MoodleWSError):
    """Raised when Moodle returns an error in the response body."""


# ══════════════════════════════════════════════════════════════════════════════
# Retry decorator
# ══════════════════════════════════════════════════════════════════════════════


def retry_on_transient(max_retries: int = 3, backoff: tuple[float, ...] = (1, 4, 16)):
    """Decorator that retries a coroutine on ``MoodleWSRetry``.

    Uses exponential backoff with the given delays (in seconds). If all
    retries are exhausted, the last exception is re-raised.

    Args:
        max_retries: Maximum number of retry attempts.
        backoff: Tuple of delay seconds for each retry.
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except MoodleWSRetry as exc:
                    last_exc = exc
                    if attempt < len(backoff):
                        delay = backoff[attempt]
                        logger.warning(
                            "Moodle WS retry %d/%d after %.1fs: %s",
                            attempt + 1, max_retries, delay, exc,
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            "Moodle WS retry %d/%d exhausted: %s",
                            attempt + 1, max_retries, exc,
                        )
            raise last_exc  # type: ignore[misc]
        return wrapper
    return decorator


# ══════════════════════════════════════════════════════════════════════════════
# MoodleClient
# ══════════════════════════════════════════════════════════════════════════════


class MoodleClient:
    """Async HTTP client for Moodle Web Services.

    Reads tenant-specific credentials (MOODLE_WS_URL, MOODLE_WS_TOKEN)
    from the application configuration. The tenant is identified by
    ``tenant_id`` passed at construction time.

    All public methods use the ``@retry_on_transient`` decorator for
    automatic retry on transient network errors.

    Args:
        tenant_id: UUID identifying the tenant whose Moodle credentials
            to use.
    """

    REST_ENDPOINT = "/webservice/rest/server.php"
    DEFAULT_TIMEOUT = 30.0

    def __init__(self, tenant_id: str, base_url: str | None = None, token: str | None = None) -> None:
        """Initialise the Moodle client.

        Args:
            tenant_id: The tenant's UUID.
            base_url: Override for Moodle base URL (used in tests).
            token: Override for Moodle WS token (used in tests).

        Raises:
            MoodleWSConfigError: If credentials are missing or empty
                and no overrides are provided.
        """
        self._tenant_id = tenant_id

        loaded_url, loaded_token = self._load_credentials()

        self._base_url = base_url.rstrip("/") if base_url else loaded_url
        self._token = token if token else loaded_token

        if not self._base_url:
            raise MoodleWSConfigError(
                f"MOODLE_WS_URL not configured for tenant {tenant_id}"
            )
        if not self._token:
            raise MoodleWSConfigError(
                f"MOODLE_WS_TOKEN not configured for tenant {tenant_id}"
            )

    def _load_credentials(self) -> tuple[str, str]:
        """Load Moodle WS URL and token from configuration.

        This reads from the application's Settings object, expecting
        multi-tenant configuration. For now, uses a single pair of
        environment variables as a simplified approach.

        Returns:
            Tuple of (base_url, token).
        """
        from app.core.config import get_settings

        settings = get_settings()
        return (
            getattr(settings, "MOODLE_WS_URL", "") or "",
            getattr(settings, "MOODLE_WS_TOKEN", "") or "",
        )

    # ── Internal HTTP call ───────────────────────────────────────────────

    async def _call(self, wsfunction: str, params: dict | None = None) -> Any:
        """Send a POST request to the Moodle WS REST endpoint.

        Args:
            wsfunction: The Moodle WS function name (e.g.
                ``core_enrol_get_enrolled_users``).
            params: Function-specific query parameters.

        Returns:
            Parsed JSON response from Moodle.

        Raises:
            MoodleWSRetry: On timeout or connection error.
            MoodleWSAuth: On HTTP 401/403.
            MoodleWSError: On HTTP 5xx.
            MoodleWSFault: On Moodle-level error in the response body.
        """
        url = f"{self._base_url}{self.REST_ENDPOINT}"
        request_params = {
            "wstoken": self._token,
            "wsfunction": wsfunction,
            "moodlewsrestformat": "json",
        }
        if params:
            request_params.update(params)

        try:
            async with httpx.AsyncClient(timeout=self.DEFAULT_TIMEOUT) as client:
                response = await client.post(url, data=request_params)
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise MoodleWSRetry(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise MoodleWSError(f"HTTP error: {exc}") from exc

        if response.status_code in (401, 403):
            raise MoodleWSAuth(
                f"Moodle authentication failed: HTTP {response.status_code}"
            )
        if response.status_code >= 500:
            raise MoodleWSError(
                f"Moodle server error: HTTP {response.status_code} - {response.text[:500]}"
            )

        # Moodle can return HTTP 200 with an error body
        try:
            data = response.json()
        except Exception as exc:
            raise MoodleWSFault(f"Invalid JSON response: {exc}") from exc

        if isinstance(data, dict) and "exception" in data:
            raise MoodleWSFault(
                f"Moodle API fault: {data.get('exception', 'unknown')} - "
                f"{data.get('errorcode', '')} - {data.get('message', '')}"
            )

        return data

    # ── Core WS function wrappers ────────────────────────────────────────

    @retry_on_transient()
    async def get_enrolled_users(self, course_id: int) -> list[dict]:
        """Get enrolled users for a Moodle course.

        Calls ``core_enrol_get_enrolled_users``.

        Args:
            course_id: The Moodle course ID.

        Returns:
            List of user dicts with keys like ``id``, ``fullname``,
            ``email``, ``roles``.
        """
        return await self._call("core_enrol_get_enrolled_users", {"courseid": course_id})

    @retry_on_transient()
    async def get_users(self, criteria: list[dict]) -> list[dict]:
        """Get Moodle users matching the given criteria.

        Calls ``core_user_get_users``.

        Args:
            criteria: List of dicts with ``key`` and ``value`` fields,
                e.g. ``[{"key": "email", "value": "test@example.com"}]``.

        Returns:
            List of matching user dicts.
        """
        # Moodle expects criteria as a list of objects with key/value
        params = {}
        for i, criterion in enumerate(criteria):
            params[f"criteria[{i}][key]"] = criterion["key"]
            params[f"criteria[{i}][value]"] = criterion["value"]
        return await self._call("core_user_get_users", params)

    @retry_on_transient()
    async def get_grades(self, course_id: int, user_ids: list[int]) -> list[dict]:
        """Get grade items for users in a course (skeleton for C-10).

        Calls ``core_grades_get_grades``.

        Args:
            course_id: The Moodle course ID.
            user_ids: List of Moodle user IDs.

        Returns:
            List of grade item dicts.
        """
        params = {
            "courseid": course_id,
            "userids": user_ids,
        }
        return await self._call("core_grades_get_grades", params)


__all__ = [
    "MoodleClient",
    "MoodleWSAuth",
    "MoodleWSConfigError",
    "MoodleWSError",
    "MoodleWSFault",
    "MoodleWSRetry",
    "retry_on_transient",
]

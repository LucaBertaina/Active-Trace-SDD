"""Tests for Moodle WS client — exception hierarchy, HTTP calls, retry logic.

Uses ``unittest.mock.patch`` to mock ``httpx.AsyncClient`` at the
``MoodleClient._call`` level.
"""

from __future__ import annotations

import httpx
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.integrations.moodle_ws import (
    MoodleClient,
    MoodleWSAuth,
    MoodleWSConfigError,
    MoodleWSError,
    MoodleWSFault,
    MoodleWSRetry,
    retry_on_transient,
)


# ══════════════════════════════════════════════════════════════════════════════
# Exception hierarchy
# ══════════════════════════════════════════════════════════════════════════════


class TestMoodleWSExceptions:
    """All Moodle WS exceptions inherit from MoodleWSError."""

    def test_inheritance(self):
        assert issubclass(MoodleWSConfigError, MoodleWSError)
        assert issubclass(MoodleWSRetry, MoodleWSError)
        assert issubclass(MoodleWSAuth, MoodleWSError)
        assert issubclass(MoodleWSFault, MoodleWSError)
        assert issubclass(MoodleWSError, Exception)


# ══════════════════════════════════════════════════════════════════════════════
# MoodleClient construction
# ══════════════════════════════════════════════════════════════════════════════


class TestMoodleClientInit:
    """MoodleClient reads credentials and validates configuration."""

    def test_init_with_overrides(self):
        """Client accepts explicit base_url and token."""
        client = MoodleClient(
            tenant_id="test-tenant",
            base_url="https://moodle.example.com",
            token="test-token-123",
        )
        assert client._base_url == "https://moodle.example.com"
        assert client._token == "test-token-123"

    def test_init_strips_trailing_slash(self):
        """base_url trailing slash is stripped."""
        client = MoodleClient(
            tenant_id="t", base_url="https://example.com/", token="t",
        )
        assert client._base_url == "https://example.com"

    def test_init_raises_on_empty_base_url(self):
        """ConfigError raised when base_url is empty."""
        with pytest.raises(MoodleWSConfigError, match="MOODLE_WS_URL"):
            MoodleClient(tenant_id="t", base_url="", token="t")

    def test_init_raises_on_empty_token(self):
        """ConfigError raised when token is empty."""
        with pytest.raises(MoodleWSConfigError, match="MOODLE_WS_TOKEN"):
            MoodleClient(tenant_id="t", base_url="https://example.com", token="")


# ══════════════════════════════════════════════════════════════════════════════
# MoodleClient._call — HTTP interaction
# ══════════════════════════════════════════════════════════════════════════════


class TestMoodleClientCall:
    """_call sends correct params and handles responses."""

    @pytest.fixture
    def client(self):
        return MoodleClient(
            tenant_id="t", base_url="https://moodle.example.com", token="tok",
        )

    @pytest.fixture
    def mock_post(self):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock:
            yield mock

    async def test_call_sends_post_with_params(self, client, mock_post):
        """_call sends POST with wstoken, wsfunction, format, and custom params."""
        mock_post.return_value = MagicMock(status_code=200, json=lambda: {"users": []})

        result = await client._call("core_enrol_get_enrolled_users", {"courseid": 42})

        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        url = mock_post.call_args.args[0]
        assert "webservice/rest/server.php" in url
        assert call_kwargs["data"]["wstoken"] == "tok"
        assert call_kwargs["data"]["wsfunction"] == "core_enrol_get_enrolled_users"
        assert call_kwargs["data"]["moodlewsrestformat"] == "json"
        assert call_kwargs["data"]["courseid"] == 42
        assert result == {"users": []}

    async def test_call_raises_retry_on_timeout(self, client):
        """Timeout raises MoodleWSRetry."""
        with patch("httpx.AsyncClient.post", side_effect=httpx.TimeoutException("timeout")):
            with pytest.raises(MoodleWSRetry):
                await client._call("some_function")

    async def test_call_raises_retry_on_connect_error(self, client):
        """ConnectionError raises MoodleWSRetry."""
        with patch("httpx.AsyncClient.post", side_effect=httpx.ConnectError("refused")):
            with pytest.raises(MoodleWSRetry):
                await client._call("some_function")

    async def test_call_raises_auth_on_401(self, client, mock_post):
        """HTTP 401 raises MoodleWSAuth."""
        mock_post.return_value = MagicMock(status_code=401)
        with pytest.raises(MoodleWSAuth):
            await client._call("some_function")

    async def test_call_raises_auth_on_403(self, client, mock_post):
        """HTTP 403 raises MoodleWSAuth."""
        mock_post.return_value = MagicMock(status_code=403)
        with pytest.raises(MoodleWSAuth):
            await client._call("some_function")

    async def test_call_raises_error_on_500(self, client, mock_post):
        """HTTP 500 raises MoodleWSError."""
        mock_post.return_value = MagicMock(status_code=500, text="Internal Error")
        with pytest.raises(MoodleWSError):
            await client._call("some_function")

    async def test_call_raises_fault_on_moodle_error(self, client, mock_post):
        """HTTP 200 with exception body raises MoodleWSFault."""
        mock_post.return_value = MagicMock(
            status_code=200,
            json=lambda: {"exception": "invalid_parameter", "errorcode": "invalidparameter", "message": "Bad param"},
        )
        with pytest.raises(MoodleWSFault, match="invalid_parameter"):
            await client._call("some_function")


# ══════════════════════════════════════════════════════════════════════════════
# MoodleClient — function wrappers
# ══════════════════════════════════════════════════════════════════════════════


class TestMoodleClientWrappers:
    """Wrapper methods call _call with correct wsfunction."""

    @pytest.fixture
    def client(self):
        return MoodleClient(
            tenant_id="t", base_url="https://moodle.example.com", token="tok",
        )

    async def test_get_enrolled_users(self, client):
        """get_enrolled_users calls core_enrol_get_enrolled_users."""
        with patch.object(client, '_call', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = [{"id": 1, "email": "a@b.com"}]
            result = await client.get_enrolled_users(course_id=42)
            mock_call.assert_awaited_once_with(
                "core_enrol_get_enrolled_users", {"courseid": 42}
            )
            assert result == [{"id": 1, "email": "a@b.com"}]

    async def test_get_users(self, client):
        """get_users calls core_user_get_users with criteria params."""
        with patch.object(client, '_call', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = {"users": [{"id": 1}]}
            criteria = [{"key": "email", "value": "test@example.com"}]
            result = await client.get_users(criteria)
            mock_call.assert_awaited_once()
            call_params = mock_call.call_args[0][1]
            assert call_params["criteria[0][key]"] == "email"
            assert call_params["criteria[0][value]"] == "test@example.com"

    async def test_get_grades(self, client):
        """get_grades calls core_grades_get_grades."""
        with patch.object(client, '_call', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = [{"gradeitems": []}]
            result = await client.get_grades(course_id=42, user_ids=[1, 2])
            mock_call.assert_awaited_once_with(
                "core_grades_get_grades", {"courseid": 42, "userids": [1, 2]}
            )
            assert result == [{"gradeitems": []}]


# ══════════════════════════════════════════════════════════════════════════════
# Retry decorator
# ══════════════════════════════════════════════════════════════════════════════


class TestRetryOnTransient:
    """retry_on_transient decorator retries on MoodleWSRetry."""

    async def test_retries_and_succeeds(self):
        """Decorator retries until success."""
        call_count = 0

        @retry_on_transient(max_retries=3, backoff=(0.01, 0.01, 0.01))
        async def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise MoodleWSRetry("transient")
            return "success"

        result = await flaky_func()
        assert result == "success"
        assert call_count == 3

    async def test_exhausts_retries(self):
        """Decorator raises after max retries."""
        call_count = 0

        @retry_on_transient(max_retries=3, backoff=(0.01, 0.01, 0.01))
        async def always_fails():
            nonlocal call_count
            call_count += 1
            raise MoodleWSRetry("always fail")

        with pytest.raises(MoodleWSRetry):
            await always_fails()
        assert call_count == 3

    async def test_does_not_retry_on_non_transient(self):
        """Decorator propagates non-MoodleWSRetry exceptions immediately."""
        call_count = 0

        @retry_on_transient(max_retries=3, backoff=(0.01,))
        async def raises_value_error():
            nonlocal call_count
            call_count += 1
            raise ValueError("non-transient")

        with pytest.raises(ValueError):
            await raises_value_error()
        assert call_count == 1

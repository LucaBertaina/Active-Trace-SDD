"""Security utilities: encryption, JWT, password hashing, email hashing, auth dependencies.

This module MUST NOT log any plaintext or sensitive values it processes.
"""

import base64
import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.core.config import get_settings

# ── Argon2 password hasher ──────────────────────────────────────────────────
_argon2_hasher = PasswordHasher()

# ── Fernet (AES-256) encryption ─────────────────────────────────────────────


def _get_fernet() -> Fernet:
    """Return a Fernet instance initialised with the configured encryption key.

    The 32-character ``ENCRYPTION_KEY`` is encoded to url-safe base64, which is
    the format Fernet expects for its 32-byte key (16 bytes AES + 16 bytes HMAC).
    """
    raw_key: str = get_settings().ENCRYPTION_KEY
    key_bytes: bytes = raw_key.encode("utf-8")
    fernet_key: bytes = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def encrypt_value(plain_text: str) -> str:
    """Encrypt *plain_text* with AES-128-CBC + HMAC-SHA256 via Fernet.

    Returns a url-safe base64-encoded Fernet token as a string.
    """
    fernet: Fernet = _get_fernet()
    cipher_bytes: bytes = fernet.encrypt(plain_text.encode("utf-8"))
    return cipher_bytes.decode("utf-8")


def decrypt_value(cipher_text: str) -> str:
    """Decrypt a Fernet token previously produced by ``encrypt_value``.

    Raises ``cryptography.fernet.InvalidToken`` if *cipher_text* is tampered
    with, was produced with a different key, or is otherwise invalid.
    """
    fernet: Fernet = _get_fernet()
    plain_bytes: bytes = fernet.decrypt(cipher_text.encode("utf-8"))
    return plain_bytes.decode("utf-8")


# ── JWT helpers ─────────────────────────────────────────────────────────────


def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token with the given claims.

    The token will include ``type="access"``, a unique ``jti``, and an
    ``exp`` claim computed from *expires_delta* (default:
    ``ACCESS_TOKEN_EXPIRE_MINUTES``).
    """
    settings = get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access", "jti": str(uuid.uuid4())})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def create_refresh_token(user_id: str) -> str:
    """Create a signed JWT refresh token for *user_id*.

    Includes ``jti`` (unique per-token ID), ``type="refresh"``, and an ``exp``
    claim computed from ``REFRESH_TOKEN_EXPIRE_DAYS``.
    """
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    claims = {
        "sub": user_id,
        "jti": str(uuid.uuid4()),
        "exp": expire,
        "type": "refresh",
    }
    return jwt.encode(claims, settings.SECRET_KEY, algorithm="HS256")


def verify_token(token: str, expected_type: str | None = None) -> dict:
    """Decode and verify a JWT token.

    Args:
        token: The JWT string to verify.
        expected_type: If provided, validates the ``type`` claim matches.

    Returns:
        The decoded payload dict.

    Raises:
        JWTError: If the token is expired, tampered, or type mismatch.
    """
    settings = get_settings()
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

    if expected_type is not None and payload.get("type") != expected_type:
        raise JWTError("Token type mismatch")

    return payload


# ── Password hashing (Argon2id) ─────────────────────────────────────────────


def hash_password(plain: str) -> str:
    """Hash *plain* password with Argon2id.

    Returns an encoded hash string starting with ``$argon2id$``.
    """
    return _argon2_hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify *plain* password against an Argon2id *hashed* string.

    Returns ``True`` if the password matches, ``False`` otherwise.
    """
    try:
        return _argon2_hasher.verify(hashed, plain)
    except Exception:
        return False


# ── Email helpers ───────────────────────────────────────────────────────────


def hash_email(email: str) -> str:
    """Compute a deterministic SHA-256 hex digest of *email*.

    The email is stripped of whitespace and lowercased before hashing.
    This is used for lookup and unique constraint purposes only —
    it is NOT a security hash (the email is also encrypted at rest).
    """
    normalized = email.strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def encrypt_email(plain_email: str) -> str:
    """Encrypt an email address for storage (Fernet AES-256)."""
    return encrypt_value(plain_email)


def decrypt_email(cipher_email: str) -> str:
    """Decrypt an email address previously encrypted with ``encrypt_email``."""
    return decrypt_value(cipher_email)


# ── Auth dependency ─────────────────────────────────────────────────────────

_bearer_scheme = HTTPBearer(auto_error=False)


async def require_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    """FastAPI dependency that resolves the current user from a Bearer JWT.

    Extracts the access token from the ``Authorization`` header, verifies it,
    and returns the decoded claims (``sub``, ``tenant_id``, ``roles``, …).

    Raises ``HTTPException(401)`` if the header is missing, the token is
    expired, or the signature is invalid.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        payload = verify_token(token, expected_type="access")
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc) or "Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return payload


__all__ = [
    "encrypt_value",
    "decrypt_value",
    "InvalidToken",
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "hash_password",
    "verify_password",
    "hash_email",
    "encrypt_email",
    "decrypt_email",
    "require_current_user",
]


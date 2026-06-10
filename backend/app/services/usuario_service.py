"""UsuarioService — business logic for user management with PII.

PII fields (dni, cuil, cbu, alias_cbu) are encrypted at rest using
Fernet AES-256 via ``encrypt_value()`` and decrypted on read via
``decrypt_value()``. Only users with ``usuarios:gestionar`` permission
should be able to access decrypted PII.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    decrypt_value,
    encrypt_value,
    hash_email,
    hash_password,
)
from app.models.enums import EstadoUsuario
from app.models.user import User
from app.repositories.user_repository import UserRepository

PII_FIELDS = ["dni", "cuil", "cbu", "alias_cbu"]


class UsuarioService:
    """Service for user CRUD with PII encryption/decryption.

    Usage::

        service = UsuarioService(session, tenant_id=tenant.id)
        user = await service.crear(data)
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._repo = UserRepository(session, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ── Helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _encrypt_pii(user: User) -> User:
        """Encrypt PII fields on the user entity in-place."""
        for field in PII_FIELDS:
            value: str | None = getattr(user, field, None)
            if value is not None:
                setattr(user, field, encrypt_value(value))
        return user

    @staticmethod
    def _decrypt_pii(user: User) -> User:
        """Decrypt PII fields on the user entity in-place."""
        for field in PII_FIELDS:
            value: str | None = getattr(user, field, None)
            if value is not None:
                try:
                    setattr(user, field, decrypt_value(value))
                except Exception:
                    # If decryption fails, leave the encrypted value
                    pass
        return user

    # ── CRUD ────────────────────────────────────────────────────────────

    async def listar(
        self,
        *,
        estado: str | None = None,
        regional: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[User]:
        """List users with optional filters.

        Returns users WITHOUT decrypted PII (use ``obtener()`` for full detail).
        """
        return await self._repo.get_many_with_filters(
            estado=estado,
            regional=regional,
            search=search,
            limit=limit,
            offset=offset,
        )

    async def crear(self, email: str, password: str, nombre: str, apellidos: str,
                    **kwargs: object) -> User:
        """Create a new user with encrypted PII.

        Args:
            email: User's email (will be encrypted + hashed).
            password: Plain-text password (will be hashed with Argon2id).
            nombre: Given name.
            apellidos: Family name.
            **kwargs: Additional fields (dni, cuil, cbu, alias_cbu, banco,
                      regional, legajo, legajo_profesional, facturador, estado).

        Returns:
            The created ``User`` with PII encrypted.
        """
        user = User(
            email=email,
            email_hash=hash_email(email),
            password_hash=hash_password(password),
            nombre=nombre,
            apellidos=apellidos,
            tenant_id=self._tenant_id,
        )
        # Set additional fields
        for key, value in kwargs.items():
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)

        # Encrypt PII before persisting
        self._encrypt_pii(user)
        return await self._repo.create(user)

    async def obtener(self, user_id: uuid.UUID) -> User | None:
        """Retrieve a user by ID with decrypted PII.

        Returns:
            The ``User`` with PII decrypted, or ``None`` if not found.
        """
        user = await self._repo.get(user_id)
        if user is not None:
            self._decrypt_pii(user)
        return user

    async def actualizar(self, user_id: uuid.UUID, **kwargs: object) -> User | None:
        """Update a user's fields, re-encrypting PII if changed.

        Args:
            user_id: The user's UUID.
            **kwargs: Fields to update.

        Returns:
            The updated ``User``, or ``None`` if not found.
        """
        user = await self._repo.get(user_id)
        if user is None:
            return None

        for key, value in kwargs.items():
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)

        # Re-encrypt PII after updates
        self._encrypt_pii(user)
        return await self._repo.update_pii(user)

    async def desactivar(self, user_id: uuid.UUID) -> User | None:
        """Soft-deactivate a user — sets ``estado=INACTIVO`` and ``is_active=False``.

        Returns:
            The updated ``User``, or ``None`` if not found.
        """
        user = await self._repo.get(user_id, include_deleted=True)
        if user is None:
            return None
        user.estado = EstadoUsuario.INACTIVO
        user.is_active = False
        return await self._repo.update(user)


__all__ = ["UsuarioService"]

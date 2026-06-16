"""PerfilService — business logic for user profile (viewing and editing own data).

PII fields (dni, cuil, cbu, alias_cbu) are decrypted for the authenticated
user when viewing their own profile. CUIL is read-only in profile edits.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    decrypt_value,
    encrypt_value,
    hash_email,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.perfil import PerfilUpdate
from app.services.audit_service import AUDIT_PERFIL_MODIFICAR, audit

PII_FIELDS = ["dni", "cuil", "cbu", "alias_cbu"]


class PerfilService:
    """Service for viewing and editing the authenticated user's own profile.

    Usage::

        service = PerfilService(session, tenant_id=tenant.id)
        profile = await service.obtener_perfil(user_id)
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._repo = UserRepository(session, tenant_id=tenant_id)
        self._session = session
        self._tenant_id = tenant_id

    @staticmethod
    def _decrypt_pii(user: User) -> User:
        """Decrypt PII fields on the user entity in-place."""
        for field in PII_FIELDS:
            value: str | None = getattr(user, field, None)
            if value is not None:
                try:
                    setattr(user, field, decrypt_value(value))
                except Exception:
                    pass
        return user

    @staticmethod
    def _encrypt_pii(user: User) -> User:
        """Encrypt PII fields on the user entity in-place."""
        for field in PII_FIELDS:
            value: str | None = getattr(user, field, None)
            if value is not None:
                setattr(user, field, encrypt_value(value))
        return user

    async def obtener_perfil(self, user_id: uuid.UUID) -> User | None:
        """Retrieve the authenticated user's profile with decrypted PII.

        Args:
            user_id: The authenticated user's UUID.

        Returns:
            User with PII decrypted, or None if not found.
        """
        user = await self._repo.get(user_id)
        if user is not None:
            self._decrypt_pii(user)
        return user

    async def actualizar_perfil(
        self,
        user_id: uuid.UUID,
        data: PerfilUpdate,
    ) -> User | None:
        """Update the authenticated user's editable profile fields.

        CUIL is intentionally excluded from updates (read-only for the user).
        PII fields are re-encrypted before persisting. An audit log entry
        is created on successful update.

        Args:
            user_id: The authenticated user's UUID.
            data: The fields to update (only non-None values are applied).

        Returns:
            Updated User with PII decrypted, or None if not found.
        """
        user = await self._repo.get(user_id)
        if user is None:
            return None

        update_data = data.model_dump(exclude_unset=True)

        # Apply updates — skip cuil explicitly
        for key, value in update_data.items():
            if key == "cuil":
                continue
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)

        # If email changed, re-hash it
        if "email" in update_data and update_data["email"] is not None:
            user.email_hash = hash_email(update_data["email"])

        # Re-encrypt PII before persisting
        self._encrypt_pii(user)
        user = await self._repo.update_pii(user)

        # Audit log
        await audit(
            accion=AUDIT_PERFIL_MODIFICAR,
            db=self._session,
            actor_id=user_id,
            tenant_id=self._tenant_id,
            detalle={
                "campos_modificados": list(update_data.keys()),
            },
        )

        # Return with decrypted PII
        self._decrypt_pii(user)
        return user


__all__ = ["PerfilService"]

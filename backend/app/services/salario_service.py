"""SalarioService — business logic for salary grid CRUD.

Manages both ``SalarioBase`` (base salary per role) and ``SalarioPlus``
(additional salary per group+role) with audit logging on all mutations.

All operations are tenant-scoped.
"""

from __future__ import annotations

import uuid
from logging import getLogger

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.salario_base import SalarioBase
from app.models.salario_plus import SalarioPlus
from app.repositories.salario_base_repository import SalarioBaseRepository
from app.repositories.salario_plus_repository import SalarioPlusRepository
from app.schemas.salario_base import SalarioBaseCreate, SalarioBaseUpdate
from app.schemas.salario_plus import SalarioPlusCreate, SalarioPlusUpdate
from app.services.audit_service import (
    AUDIT_SALARIO_BASE_CREAR,
    AUDIT_SALARIO_BASE_MODIFICAR,
    AUDIT_SALARIO_PLUS_CREAR,
    AUDIT_SALARIO_PLUS_MODIFICAR,
    audit,
)

logger = getLogger(__name__)


class SalarioService:
    """Service layer for base and plus salary operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        self.db = db
        self._tenant_id = tenant_id
        self._actor_id = actor_id
        self._base_repo = SalarioBaseRepository(db, tenant_id=tenant_id)
        self._plus_repo = SalarioPlusRepository(db, tenant_id=tenant_id)

    # ── SalarioBase ────────────────────────────────────────────────────────

    async def listar_base(self) -> list[SalarioBase]:
        """Return all non-deleted base salary records for the tenant."""
        return await self._base_repo.get_many()

    async def obtener_base(self, base_id: uuid.UUID) -> SalarioBase | None:
        """Return a single base salary record by id."""
        return await self._base_repo.get(base_id)

    async def crear_base(self, data: SalarioBaseCreate) -> SalarioBase:
        """Create a new base salary record and audit.

        Args:
            data: The base salary creation data.

        Returns:
            The created ``SalarioBase`` instance.
        """
        entity = SalarioBase(
            tenant_id=self._tenant_id,
            rol=data.rol,
            monto=data.monto,
            desde=data.desde,
            hasta=data.hasta,
        )
        result = await self._base_repo.create(entity)

        await audit(
            accion=AUDIT_SALARIO_BASE_CREAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "salario_base_id": str(result.id),
                "rol": result.rol,
                "monto": float(result.monto),
                "desde": str(result.desde),
                "hasta": str(result.hasta) if result.hasta else None,
            },
        )

        logger.info(
            "SalarioBase creado: id=%s rol=%s monto=%s",
            result.id, result.rol, result.monto,
        )
        return result

    async def actualizar_base(
        self, base_id: uuid.UUID, data: SalarioBaseUpdate,
    ) -> SalarioBase:
        """Update an existing base salary record and audit.

        Args:
            base_id: UUID of the record to update.
            data: Partial update data.

        Returns:
            The updated ``SalarioBase`` instance.

        Raises:
            ValueError: If the record does not exist.
        """
        entity = await self._base_repo.get(base_id)
        if entity is None:
            raise ValueError(f"SalarioBase not found: {base_id}")

        old_values = {
            "rol": entity.rol,
            "monto": float(entity.monto),
            "desde": str(entity.desde),
            "hasta": str(entity.hasta) if entity.hasta else None,
        }

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(entity, field, value)

        result = await self._base_repo.update(entity)

        await audit(
            accion=AUDIT_SALARIO_BASE_MODIFICAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "salario_base_id": str(result.id),
                "old": old_values,
                "new": {
                    "rol": result.rol,
                    "monto": float(result.monto),
                    "desde": str(result.desde),
                    "hasta": str(result.hasta) if result.hasta else None,
                },
            },
        )

        return result

    async def eliminar_base(self, base_id: uuid.UUID) -> None:
        """Soft-delete a base salary record.

        Args:
            base_id: UUID of the record to delete.

        Raises:
            ValueError: If the record does not exist.
        """
        entity = await self._base_repo.get(base_id)
        if entity is None:
            raise ValueError(f"SalarioBase not found: {base_id}")

        await self._base_repo.soft_delete(base_id)

    # ── SalarioPlus ────────────────────────────────────────────────────────

    async def listar_plus(self) -> list[SalarioPlus]:
        """Return all non-deleted plus salary records for the tenant."""
        return await self._plus_repo.get_many()

    async def obtener_plus(self, plus_id: uuid.UUID) -> SalarioPlus | None:
        """Return a single plus salary record by id."""
        return await self._plus_repo.get(plus_id)

    async def crear_plus(self, data: SalarioPlusCreate) -> SalarioPlus:
        """Create a new plus salary record and audit.

        Args:
            data: The plus salary creation data.

        Returns:
            The created ``SalarioPlus`` instance.
        """
        entity = SalarioPlus(
            tenant_id=self._tenant_id,
            grupo=data.grupo,
            rol=data.rol,
            descripcion=data.descripcion,
            monto=data.monto,
            desde=data.desde,
            hasta=data.hasta,
        )
        result = await self._plus_repo.create(entity)

        await audit(
            accion=AUDIT_SALARIO_PLUS_CREAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "salario_plus_id": str(result.id),
                "grupo": result.grupo,
                "rol": result.rol,
                "monto": float(result.monto),
                "desde": str(result.desde),
                "hasta": str(result.hasta) if result.hasta else None,
            },
        )

        logger.info(
            "SalarioPlus creado: id=%s grupo=%s rol=%s monto=%s",
            result.id, result.grupo, result.rol, result.monto,
        )
        return result

    async def actualizar_plus(
        self, plus_id: uuid.UUID, data: SalarioPlusUpdate,
    ) -> SalarioPlus:
        """Update an existing plus salary record and audit.

        Args:
            plus_id: UUID of the record to update.
            data: Partial update data.

        Returns:
            The updated ``SalarioPlus`` instance.

        Raises:
            ValueError: If the record does not exist.
        """
        entity = await self._plus_repo.get(plus_id)
        if entity is None:
            raise ValueError(f"SalarioPlus not found: {plus_id}")

        old_values = {
            "grupo": entity.grupo,
            "rol": entity.rol,
            "descripcion": entity.descripcion,
            "monto": float(entity.monto),
            "desde": str(entity.desde),
            "hasta": str(entity.hasta) if entity.hasta else None,
        }

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(entity, field, value)

        result = await self._plus_repo.update(entity)

        await audit(
            accion=AUDIT_SALARIO_PLUS_MODIFICAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "salario_plus_id": str(result.id),
                "old": old_values,
                "new": {
                    "grupo": result.grupo,
                    "rol": result.rol,
                    "descripcion": result.descripcion,
                    "monto": float(result.monto),
                    "desde": str(result.desde),
                    "hasta": str(result.hasta) if result.hasta else None,
                },
            },
        )

        return result

    async def eliminar_plus(self, plus_id: uuid.UUID) -> None:
        """Soft-delete a plus salary record.

        Args:
            plus_id: UUID of the record to delete.

        Raises:
            ValueError: If the record does not exist.
        """
        entity = await self._plus_repo.get(plus_id)
        if entity is None:
            raise ValueError(f"SalarioPlus not found: {plus_id}")

        await self._plus_repo.soft_delete(plus_id)


__all__ = [
    "SalarioService",
]

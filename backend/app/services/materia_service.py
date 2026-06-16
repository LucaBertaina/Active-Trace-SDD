"""MateriaService — business logic for Materia CRUD.

Validates:
- Uniqueness of ``codigo`` per tenant (via IntegrityError catch from DB).
- Existence checks before operations.
"""

from __future__ import annotations

import uuid
from logging import getLogger

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.materia import Materia
from app.models.enums import EstadoEntidad
from app.repositories.materia_repository import MateriaRepository
from app.schemas.estructura_academica import MateriaCreate, MateriaUpdate

logger = getLogger(__name__)


class MateriaService:
    """Service layer for Materia operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = MateriaRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    async def listar(self, estado: str | None = None) -> list[Materia]:
        """Return all materias, optionally filtered by estado."""
        filters = {}
        if estado:
            filters["estado"] = EstadoEntidad(estado)
        return await self.repo.get_many(filters=filters if filters else None)

    async def obtener(self, materia_id: uuid.UUID) -> Materia:
        """Return a single materia by id.

        Raises:
            HTTPException(404): if not found or belongs to a different tenant.
        """
        materia = await self.repo.get(materia_id)
        if materia is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Materia not found",
            )
        return materia

    async def crear(self, data: MateriaCreate) -> Materia:
        """Create a new materia.

        Raises:
            ValueError: if a materia with the same codigo already exists
                in this tenant.
        """
        entity = Materia(
            tenant_id=self._tenant_id,
            codigo=data.codigo,
            nombre=data.nombre,
            grupo_plus=data.grupo_plus,
            estado=EstadoEntidad(data.estado) if data.estado else EstadoEntidad.ACTIVA,
        )
        try:
            return await self.repo.create(entity)
        except IntegrityError as exc:
            await self.db.rollback()
            logger.warning("Duplicate materia codigo '%s' for tenant %s", data.codigo, self._tenant_id)
            raise ValueError(f"Ya existe una materia con codigo '{data.codigo}'") from exc

    async def actualizar(self, materia_id: uuid.UUID, data: MateriaUpdate) -> Materia:
        """Update an existing materia (partial update).

        Raises:
            HTTPException(404): if not found.
            ValueError: if updated codigo conflicts with an existing one.
        """
        materia = await self.obtener(materia_id)

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "estado" and value is not None:
                value = EstadoEntidad(value)
            setattr(materia, field, value)

        try:
            return await self.repo.update(materia)
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError(f"Ya existe una materia con codigo '{data.codigo}'") from exc

    async def desactivar(self, materia_id: uuid.UUID) -> Materia:
        """Deactivate a materia (set estado = INACTIVA).

        Raises:
            HTTPException(404): if not found.
        """
        materia = await self.obtener(materia_id)
        materia.estado = EstadoEntidad.INACTIVA
        return await self.repo.update(materia)


__all__ = [
    "MateriaService",
]

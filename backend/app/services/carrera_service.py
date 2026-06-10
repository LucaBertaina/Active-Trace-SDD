"""CarreraService — business logic for Carrera CRUD.

Validates:
- Uniqueness of ``codigo`` per tenant (via IntegrityError catch from DB).
- Transition to INACTIVA only if no active cohorts exist.
- Existence checks before operations.
"""

from __future__ import annotations

import uuid
from logging import getLogger

from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.enums import EstadoEntidad
from app.repositories.carrera_repository import CarreraRepository
from app.schemas.estructura_academica import CarreraCreate, CarreraUpdate

logger = getLogger(__name__)


class CarreraService:
    """Service layer for Carrera operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = CarreraRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    async def listar(self) -> list[Carrera]:
        """Return all carreras for the active tenant."""
        return await self.repo.get_many()

    async def obtener(self, carrera_id: uuid.UUID) -> Carrera:
        """Return a single carrera by id.

        Raises:
            HTTPException(404): if not found or belongs to a different tenant.
        """
        carrera = await self.repo.get(carrera_id)
        if carrera is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Carrera not found",
            )
        return carrera

    async def crear(self, data: CarreraCreate) -> Carrera:
        """Create a new carrera.

        Raises:
            ValueError: if a carrera with the same codigo already exists
                in this tenant.
        """
        entity = Carrera(
            tenant_id=self._tenant_id,
            codigo=data.codigo,
            nombre=data.nombre,
            estado=EstadoEntidad(data.estado) if data.estado else EstadoEntidad.ACTIVA,
        )
        try:
            return await self.repo.create(entity)
        except IntegrityError as exc:
            await self.db.rollback()
            logger.warning("Duplicate codigo '%s' for tenant %s", data.codigo, self._tenant_id)
            raise ValueError(f"Ya existe una carrera con codigo '{data.codigo}'") from exc

    async def actualizar(self, carrera_id: uuid.UUID, data: CarreraUpdate) -> Carrera:
        """Update an existing carrera (partial update).

        Raises:
            HTTPException(404): if not found.
            ValueError: if updated codigo conflicts with an existing one.
        """
        carrera = await self.obtener(carrera_id)

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "estado" and value is not None:
                value = EstadoEntidad(value)
            setattr(carrera, field, value)

        try:
            return await self.repo.update(carrera)
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError(f"Ya existe una carrera con codigo '{data.codigo}'") from exc

    async def desactivar(self, carrera_id: uuid.UUID) -> Carrera:
        """Deactivate a carrera (set estado = INACTIVA).

        Raises:
            HTTPException(404): if not found.
            ValueError: if the carrera has active cohorts.
        """
        carrera = await self.obtener(carrera_id)

        # Check for active cohorts
        active_cohortes = await self._tiene_cohortes_activas(carrera_id)
        if active_cohortes:
            raise ValueError(
                f"No se puede desactivar la carrera '{carrera.codigo}': "
                f"tiene cohortes activas"
            )

        carrera.estado = EstadoEntidad.INACTIVA
        return await self.repo.update(carrera)

    async def _tiene_cohortes_activas(self, carrera_id: uuid.UUID) -> bool:
        """Check if a carrera has any active (non-deleted) cohortes."""
        query = (
            select(func.count())
            .select_from(Cohorte)
            .where(
                Cohorte.carrera_id == carrera_id,
                Cohorte.tenant_id == self._tenant_id,
                Cohorte.estado == EstadoEntidad.ACTIVA,
                Cohorte.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        count = result.scalar_one()
        return count > 0


__all__ = [
    "CarreraService",
]

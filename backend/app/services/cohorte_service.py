"""CohorteService — business logic for Cohorte CRUD.

Validates:
- The parent Carrera exists and is ACTIVE before creating a Cohorte.
- Uniqueness of ``nombre`` per (tenant_id, carrera_id).
- Existence checks before operations.
"""

from __future__ import annotations

import uuid
from datetime import date
from logging import getLogger

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.enums import EstadoEntidad
from app.repositories.cohorte_repository import CohorteRepository
from app.repositories.carrera_repository import CarreraRepository
from app.schemas.estructura_academica import CohorteCreate, CohorteUpdate

logger = getLogger(__name__)


class CohorteService:
    """Service layer for Cohorte operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = CohorteRepository(db, tenant_id=tenant_id)
        self._carrera_repo = CarreraRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    async def listar(self, carrera_id: uuid.UUID | None = None) -> list[Cohorte]:
        """Return all cohortes, optionally filtered by carrera_id."""
        if carrera_id:
            return await self.repo.get_by_carrera(carrera_id)
        return await self.repo.get_many()

    async def obtener(self, cohorte_id: uuid.UUID) -> Cohorte:
        """Return a single cohorte by id.

        Raises:
            HTTPException(404): if not found or belongs to a different tenant.
        """
        cohorte = await self.repo.get(cohorte_id)
        if cohorte is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cohorte not found",
            )
        return cohorte

    async def crear(self, data: CohorteCreate) -> Cohorte:
        """Create a new cohorte.

        Validates that the parent carrera exists and is ACTIVE.

        Raises:
            HTTPException(404): if the carrera does not exist.
            ValueError: if the carrera is INACTIVA, or a cohorte with the
                same nombre already exists in this tenant+carrera.
        """
        # Validate carrera exists and is active
        carrera = await self._carrera_repo.get(data.carrera_id)
        if carrera is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Carrera not found",
            )
        if carrera.estado != EstadoEntidad.ACTIVA:
            raise ValueError(
                f"No se puede crear una cohorte en una carrera inactiva "
                f"('{carrera.codigo}')"
            )

        today = date.today()
        anio = data.anio if data.anio is not None else today.year
        vig_desde = data.vig_desde if data.vig_desde is not None else date(anio, 1, 1)

        entity = Cohorte(
            tenant_id=self._tenant_id,
            carrera_id=data.carrera_id,
            nombre=data.nombre,
            anio=anio,
            vig_desde=vig_desde,
            vig_hasta=data.vig_hasta,
            estado=EstadoEntidad(data.estado) if data.estado else EstadoEntidad.ACTIVA,
        )
        try:
            return await self.repo.create(entity)
        except IntegrityError as exc:
            await self.db.rollback()
            logger.warning(
                "Duplicate cohorte nombre '%s' for tenant %s, carrera %s",
                data.nombre, self._tenant_id, data.carrera_id,
            )
            raise ValueError(
                f"Ya existe una cohorte con nombre '{data.nombre}' "
                f"en esta carrera"
            ) from exc

    async def actualizar(self, cohorte_id: uuid.UUID, data: CohorteUpdate) -> Cohorte:
        """Update an existing cohorte (partial update).

        Raises:
            HTTPException(404): if not found.
            ValueError: if updated data causes a conflict.
        """
        cohorte = await self.obtener(cohorte_id)

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "estado" and value is not None:
                value = EstadoEntidad(value)
            setattr(cohorte, field, value)

        try:
            return await self.repo.update(cohorte)
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError(
                f"Ya existe una cohorte con nombre '{data.nombre}' en esta carrera"
            ) from exc

    async def desactivar(self, cohorte_id: uuid.UUID) -> Cohorte:
        """Deactivate a cohorte (set estado = INACTIVA).

        Raises:
            HTTPException(404): if not found.
        """
        cohorte = await self.obtener(cohorte_id)
        cohorte.estado = EstadoEntidad.INACTIVA
        return await self.repo.update(cohorte)


__all__ = [
    "CohorteService",
]

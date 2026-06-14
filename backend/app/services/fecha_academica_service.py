"""FechaAcademicaService — business logic for academic date calendarisation.

Provides CRUD operations for FechaAcademica (F5.4) with audit logging.
"""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import TipoEvaluacion
from app.models.fecha_academica import FechaAcademica
from app.repositories.fecha_academica_repository import FechaAcademicaRepository
from app.services.audit_service import AUDIT_FECHA_ACADEMICA_CREAR, audit
from app.schemas.coloquio import FechaAcademicaCreate, FechaAcademicaUpdate


class FechaAcademicaService:
    """Service layer for academic date operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = FechaAcademicaRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ══════════════════════════════════════════════════════════════════════════
    # Create
    # ══════════════════════════════════════════════════════════════════════════

    async def crear(self, data: FechaAcademicaCreate, actor_id: uuid.UUID) -> FechaAcademica:
        """Create a new fecha academica."""
        entity = FechaAcademica(
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            tipo=data.tipo,
            numero=data.numero,
            periodo=data.periodo,
            fecha=data.fecha,
            titulo=data.titulo,
        )
        entity = await self.repo.create(entity)

        await audit(
            db=self.db,
            accion=AUDIT_FECHA_ACADEMICA_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "fecha_academica_id": str(entity.id),
                "tipo": data.tipo.value,
                "titulo": data.titulo,
                "fecha": data.fecha.isoformat(),
            },
        )

        return entity

    # ══════════════════════════════════════════════════════════════════════════
    # Read
    # ══════════════════════════════════════════════════════════════════════════

    async def listar(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        tipo: TipoEvaluacion | None = None,
        periodo: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FechaAcademica]:
        """List fechas academicas with optional filters."""
        return await self.repo.get_many_filtered(
            materia_id=materia_id,
            cohorte_id=cohorte_id,
            tipo=tipo,
            periodo=periodo,
            limit=limit,
            offset=offset,
        )

    async def obtener(self, fecha_id: uuid.UUID) -> FechaAcademica:
        """Get a single fecha academica by ID.

        Raises:
            HTTPException(404): if not found.
        """
        entity = await self.repo.get(fecha_id)
        if entity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fecha academica not found",
            )
        return entity

    # ══════════════════════════════════════════════════════════════════════════
    # Update
    # ══════════════════════════════════════════════════════════════════════════

    async def actualizar(
        self,
        fecha_id: uuid.UUID,
        data: FechaAcademicaUpdate,
    ) -> FechaAcademica:
        """Update editable fields of a fecha academica.

        Raises:
            HTTPException(404): if not found.
        """
        entity = await self.repo.get(fecha_id)
        if entity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fecha academica not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(entity, field, value)

        return await self.repo.update(entity)

    # ══════════════════════════════════════════════════════════════════════════
    # Delete
    # ══════════════════════════════════════════════════════════════════════════

    async def eliminar(self, fecha_id: uuid.UUID) -> None:
        """Soft-delete a fecha academica.

        Raises:
            HTTPException(404): if not found.
        """
        entity = await self.repo.get(fecha_id)
        if entity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fecha academica not found",
            )

        await self.repo.soft_delete(fecha_id)


__all__ = ["FechaAcademicaService"]

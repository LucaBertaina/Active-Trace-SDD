"""ProgramaMateriaService — business logic for academic program documents.

Provides create, list, get, and soft-delete operations for ProgramaMateria
(append-only documental entity — no update per D1).
"""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.programa_materia import ProgramaMateria
from app.repositories.programa_materia_repository import ProgramaMateriaRepository
from app.services.audit_service import AUDIT_PROGRAMA_MATERIA_CREAR, audit
from app.schemas.programa_materia import ProgramaMateriaCreate


class ProgramaMateriaService:
    """Service layer for academic program document operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = ProgramaMateriaRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ══════════════════════════════════════════════════════════════════════════
    # Create
    # ══════════════════════════════════════════════════════════════════════════

    async def crear(self, data: ProgramaMateriaCreate, actor_id: uuid.UUID) -> ProgramaMateria:
        """Create a new program document with audit trail.

        Args:
            data: The program creation data.
            actor_id: UUID of the user creating the program.

        Returns:
            The created ``ProgramaMateria`` instance.
        """
        entity = ProgramaMateria(
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            carrera_id=data.carrera_id,
            cohorte_id=data.cohorte_id,
            titulo=data.titulo,
            referencia_archivo=data.referencia_archivo,
        )
        entity = await self.repo.create(entity)

        await audit(
            db=self.db,
            accion=AUDIT_PROGRAMA_MATERIA_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "programa_materia_id": str(entity.id),
                "titulo": data.titulo,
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
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProgramaMateria]:
        """List program documents with optional filters, ordered by cargado_at desc."""
        return await self.repo.get_many_filtered(
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            limit=limit,
            offset=offset,
        )

    async def obtener(self, programa_id: uuid.UUID) -> ProgramaMateria:
        """Get a single program document by ID.

        Raises:
            HTTPException(404): if not found.
        """
        entity = await self.repo.get(programa_id)
        if entity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Programa de materia not found",
            )
        return entity

    # ══════════════════════════════════════════════════════════════════════════
    # Delete
    # ══════════════════════════════════════════════════════════════════════════

    async def eliminar(self, programa_id: uuid.UUID) -> None:
        """Soft-delete a program document.

        Raises:
            HTTPException(404): if not found.
        """
        entity = await self.repo.get(programa_id)
        if entity is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Programa de materia not found",
            )
        await self.repo.soft_delete(programa_id)


__all__ = ["ProgramaMateriaService"]

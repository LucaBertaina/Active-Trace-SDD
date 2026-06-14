"""GuardiaService — business logic for guardia registration and management.

Implements:
- D4: Guardia with denormalized materia/carrera/cohorte FKs.
- Guardia states: Pendiente → Realizada | Cancelada.
- Own vs. global filtering based on user identity.
"""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import DiaSemana, EstadoGuardia
from app.models.guardia import Guardia
from app.repositories.guardia_repository import GuardiaRepository
from app.schemas.guardia import GuardiaCreate, GuardiaUpdate
from app.services.audit_service import AUDIT_GUARDIA_CREAR, audit


class GuardiaService:
    """Service layer for Guardia operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.repo = GuardiaRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ══════════════════════════════════════════════════════════════════════════
    # Create
    # ══════════════════════════════════════════════════════════════════════════

    async def registrar_guardia(
        self,
        data: GuardiaCreate,
        actor_id: uuid.UUID,
    ) -> Guardia:
        """Register a new guardia with state Pendiente.

        Raises:
            ValueError: if the guardia data is invalid.
        """
        guardia = Guardia(
            tenant_id=self._tenant_id,
            asignacion_id=data.asignacion_id,
            materia_id=data.materia_id,
            carrera_id=data.carrera_id,
            cohorte_id=data.cohorte_id,
            dia=data.dia,
            horario=data.horario,
            estado=data.estado,
            comentarios=data.comentarios,
        )
        guardia = await self.repo.create(guardia)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_GUARDIA_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "guardia_id": str(guardia.id),
                "dia": guardia.dia.value,
                "horario": guardia.horario.isoformat()[:5],
            },
        )

        return guardia

    # ══════════════════════════════════════════════════════════════════════════
    # Read
    # ══════════════════════════════════════════════════════════════════════════

    async def obtener_guardia(self, guardia_id: uuid.UUID) -> Guardia:
        """Return a single guardia by id.

        Raises:
            HTTPException(404): if not found.
        """
        guardia = await self.repo.get(guardia_id)
        if guardia is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Guardia not found",
            )
        return guardia

    async def listar_guardias_propias(
        self,
        asignacion_id: uuid.UUID,
        *,
        materia_id: uuid.UUID | None = None,
        estado: EstadoGuardia | None = None,
        dia: DiaSemana | None = None,
    ) -> list[Guardia]:
        """Return guardias filtered by asignacion_id (own guardias).

        Additional optional filters can be applied.
        """
        return await self.repo.get_many_filtered(
            asignacion_id=asignacion_id,
            materia_id=materia_id,
            estado=estado,
            dia=dia,
        )

    async def listar_guardias_global(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        dia: DiaSemana | None = None,
        estado: EstadoGuardia | None = None,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Guardia]:
        """Return all guardias in the tenant with optional filters.

        This is the global view used by COORDINADOR/ADMIN.
        """
        return await self.repo.get_many_filtered(
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            dia=dia,
            estado=estado,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            limit=limit,
            offset=offset,
        )

    # ══════════════════════════════════════════════════════════════════════════
    # Update
    # ══════════════════════════════════════════════════════════════════════════

    async def actualizar_estado_guardia(
        self,
        guardia_id: uuid.UUID,
        data: GuardiaUpdate,
        actor_id: uuid.UUID,
        *,
        es_coordinador: bool = False,
        creador_asignacion_id: uuid.UUID | None = None,
    ) -> Guardia:
        """Update a guardia's state/metadata.

        Ownership validation:
        - Only the creator or COORDINADOR/ADMIN can modify.
        - If ``es_coordinador`` is True, ownership is bypassed.

        Raises:
            HTTPException(403): if not authorized.
            HTTPException(404): if not found.
        """
        guardia = await self.repo.get(guardia_id)
        if guardia is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Guardia not found",
            )

        # Ownership check
        if not es_coordinador:
            if creador_asignacion_id is None or guardia.asignacion_id != creador_asignacion_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot modify a guardia created by another user",
                )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(guardia, field, value)

        return await self.repo.update(guardia)


__all__ = ["GuardiaService"]

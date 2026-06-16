"""FacturaService — business logic for invoice management.

Handles CRUD for facturas with strict estado transition:
- ``PENDIENTE`` → ``ABONADA`` only (no reverse).
- Creation validated: only facturante users can have facturas.
"""

from __future__ import annotations

import uuid
from logging import getLogger

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoFactura
from app.models.factura import Factura
from app.repositories.factura_repository import FacturaRepository
from app.repositories.user_repository import UserRepository
from app.schemas.factura import FacturaCreate
from app.services.audit_service import AUDIT_FACTURA_CAMBIAR_ESTADO, audit

logger = getLogger(__name__)


class FacturaService:
    """Service layer for Factura operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        self.db = db
        self._tenant_id = tenant_id
        self._actor_id = actor_id
        self._repo = FacturaRepository(db, tenant_id=tenant_id)
        self._user_repo = UserRepository(db, tenant_id=tenant_id)

    # ── Query ──────────────────────────────────────────────────────────────

    async def listar(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoFactura | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Factura]:
        """Return facturas with optional filtering."""
        return await self._repo.find_by_filters(
            usuario_id=usuario_id,
            periodo=periodo,
            estado=estado,
            limit=limit,
            offset=offset,
        )

    async def obtener(self, factura_id: uuid.UUID) -> Factura | None:
        """Return a single factura by id."""
        return await self._repo.get(factura_id)

    # ── Create ─────────────────────────────────────────────────────────────

    async def crear(self, data: FacturaCreate) -> Factura:
        """Create a new factura for a facturante docente.

        Validates that the referenced user exists and is a facturante.

        Args:
            data: The factura creation data.

        Returns:
            The created ``Factura`` instance.

        Raises:
            ValueError: If the user does not exist or is not a facturante.
        """
        # Validate user exists and is facturante
        user = await self._user_repo.get(data.usuario_id)
        if user is None:
            raise ValueError(f"User not found: {data.usuario_id}")
        if not user.facturador:
            raise ValueError(
                f"User {data.usuario_id} is not a facturante — "
                f"cannot create factura",
            )

        entity = Factura(
            tenant_id=self._tenant_id,
            usuario_id=data.usuario_id,
            periodo=data.periodo,
            detalle=data.detalle,
            referencia_archivo=data.referencia_archivo,
            tamano_kb=data.tamano_kb,
        )
        result = await self._repo.create(entity)

        logger.info(
            "Factura creada: id=%s usuario_id=%s periodo=%s",
            result.id, result.usuario_id, result.periodo,
        )
        return result

    # ── Estado transition ──────────────────────────────────────────────────

    async def cambiar_estado(
        self, factura_id: uuid.UUID, nuevo_estado: EstadoFactura,
    ) -> Factura:
        """Transition a factura from PENDIENTE → ABONADA.

        The only allowed transition is ``PENDIENTE → ABONADA``.
        Reverse transition is rejected.

        Args:
            factura_id: UUID of the factura to update.
            nuevo_estado: Target estado (must be ``ABONADA``).

        Returns:
            The updated ``Factura`` instance.

        Raises:
            ValueError: If the factura does not exist or transition is invalid.
        """
        factura = await self._repo.get(factura_id)
        if factura is None:
            raise ValueError(f"Factura not found: {factura_id}")

        # Only PENDIENTE → ABONADA is allowed
        if factura.estado != EstadoFactura.PENDIENTE:
            raise ValueError(
                f"Cannot transition factura {factura_id} from "
                f"'{factura.estado.value}' → '{nuevo_estado.value}'. "
                f"Only PENDIENTE → ABONADA is allowed.",
            )

        if nuevo_estado != EstadoFactura.ABONADA:
            raise ValueError(
                f"Cannot transition factura {factura_id} to "
                f"'{nuevo_estado.value}'. Only PENDIENTE → ABONADA is allowed.",
            )

        result = await self._repo.update_estado(factura_id, nuevo_estado)
        if result is None:
            raise ValueError(f"Factura not found: {factura_id}")

        await audit(
            accion=AUDIT_FACTURA_CAMBIAR_ESTADO,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "factura_id": str(factura_id),
                "estado_anterior": EstadoFactura.PENDIENTE.value,
                "estado_nuevo": EstadoFactura.ABONADA.value,
            },
        )

        logger.info(
            "Factura %s: %s → %s",
            factura_id, EstadoFactura.PENDIENTE.value, EstadoFactura.ABONADA.value,
        )
        return result

    async def eliminar(self, factura_id: uuid.UUID) -> None:
        """Soft-delete a factura.

        Args:
            factura_id: UUID of the factura to delete.

        Raises:
            ValueError: If the factura does not exist.
        """
        factura = await self._repo.get(factura_id)
        if factura is None:
            raise ValueError(f"Factura not found: {factura_id}")

        await self._repo.soft_delete(factura_id)


__all__ = [
    "FacturaService",
]

"""AvisoService — business logic for the internal notice board.

Handles publication, visibility filtering, acknowledgment, and
audit logging for avisos (notices).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.aviso import Aviso
from app.repositories.aviso_repository import AvisoRepository
from app.schemas.aviso import AvisoCreateSchema, AvisoUpdateSchema
from app.services.audit_service import (
    AUDIT_AVISO_CONFIRMAR,
    AUDIT_AVISO_PUBLICAR,
    audit,
)


class AvisoService:
    """Business logic for aviso operations."""

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        usuario_actual: uuid.UUID,
    ) -> None:
        self.session = db
        self.tenant_id = tenant_id
        self.usuario_actual = usuario_actual
        self.repo = AvisoRepository(db, tenant_id=tenant_id)

    # ── Publicar ────────────────────────────────────────────────────────

    async def publicar(self, datos: AvisoCreateSchema) -> Aviso:
        """Publish a new aviso.

        Args:
            datos: Validated creation data.

        Returns:
            The persisted ``Aviso`` instance.

        Raises:
            ValueError: If business rules are violated.
        """
        self._validar_alcance(datos.alcance, datos.materia_id, datos.cohorte_id)
        self._validar_fechas(datos.inicio_en, datos.fin_en)

        aviso = Aviso(
            tenant_id=self.tenant_id,
            alcance=datos.alcance,
            materia_id=datos.materia_id,
            cohorte_id=datos.cohorte_id,
            rol_destino=datos.rol_destino,
            severidad=datos.severidad,
            titulo=datos.titulo,
            cuerpo=datos.cuerpo,
            inicio_en=datos.inicio_en,
            fin_en=datos.fin_en,
            orden=datos.orden,
            activo=datos.activo,
            publicado_por=self.usuario_actual,
            requiere_ack=datos.requiere_ack,
        )
        created = await self.repo.create(aviso)

        await audit(
            db=self.session,
            accion=AUDIT_AVISO_PUBLICAR,
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "aviso_id": str(created.id),
                "alcance": created.alcance.value,
                "severidad": created.severidad.value,
                "accion": "publicar",
            },
        )
        return created

    # ── Actualizar ───────────────────────────────────────────────────────

    async def actualizar(self, aviso_id: uuid.UUID, datos: AvisoUpdateSchema) -> Aviso | None:
        """Update an existing aviso.

        Args:
            aviso_id: UUID of the aviso to update.
            datos: Validated update data (partial).

        Returns:
            The updated ``Aviso``, or ``None`` if not found.
        """
        aviso = await self.repo.get(aviso_id)
        if aviso is None:
            return None

        # Apply partial updates
        update_data = datos.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(aviso, field, value)

        # Re-validate business rules with merged data
        self._validar_alcance(aviso.alcance, aviso.materia_id, aviso.cohorte_id)
        self._validar_fechas(aviso.inicio_en, aviso.fin_en)

        updated = await self.repo.update(aviso)

        await audit(
            db=self.session,
            accion=AUDIT_AVISO_PUBLICAR,
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "aviso_id": str(updated.id),
                "accion": "actualizar",
                "campos_actualizados": list(update_data.keys()),
            },
        )
        return updated

    # ── Eliminar (soft-delete) ───────────────────────────────────────────

    async def eliminar(self, aviso_id: uuid.UUID) -> bool:
        """Soft-delete an aviso.

        Args:
            aviso_id: UUID of the aviso to delete.

        Returns:
            ``True`` if deleted, ``False`` if not found.
        """
        aviso = await self.repo.get(aviso_id)
        if aviso is None:
            return False

        await self.repo.soft_delete(aviso_id)

        await audit(
            db=self.session,
            accion=AUDIT_AVISO_PUBLICAR,
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "aviso_id": str(aviso_id),
                "accion": "eliminar",
            },
        )
        return True

    # ── Obtener ──────────────────────────────────────────────────────────

    async def obtener(
        self,
        aviso_id: uuid.UUID,
        incluir_ack_usuario_id: uuid.UUID | None = None,
    ) -> dict | None:
        """Get a single aviso with optional acknowledgment status.

        Args:
            aviso_id: UUID of the aviso.
            incluir_ack_usuario_id: If provided, includes the user's
                acknowledgment status.

        Returns:
            Dict with aviso data and optional ``confirmado`` / ``confirmado_at``,
            or ``None`` if not found.
        """
        aviso = await self.repo.get(aviso_id)
        if aviso is None:
            return None

        result = {
            "id": aviso.id,
            "alcance": aviso.alcance,
            "severidad": aviso.severidad,
            "titulo": aviso.titulo,
            "cuerpo": aviso.cuerpo,
            "inicio_en": aviso.inicio_en,
            "fin_en": aviso.fin_en,
            "orden": aviso.orden,
            "activo": aviso.activo,
            "requiere_ack": aviso.requiere_ack,
            "materia_id": aviso.materia_id,
            "cohorte_id": aviso.cohorte_id,
            "rol_destino": aviso.rol_destino,
            "publicado_por": aviso.publicado_por,
            "confirmado": False,
            "confirmado_at": None,
        }

        if incluir_ack_usuario_id is not None:
            ack = await self.repo.get_ack_status(aviso_id, incluir_ack_usuario_id)
            if ack is not None:
                result["confirmado"] = True
                result["confirmado_at"] = ack.confirmado_at

        return result

    # ── Listar visibles ──────────────────────────────────────────────────

    async def listar_visibles(
        self,
        usuario_id: uuid.UUID,
        roles: list[str],
        materia_ids: list[uuid.UUID],
        cohorte_ids: list[uuid.UUID],
    ) -> list[dict]:
        """List avisos visible to a user, enriched with ack status.

        Args:
            usuario_id: UUID of the user.
            roles: List of role names.
            materia_ids: List of materia UUIDs.
            cohorte_ids: List of cohorte UUIDs.

        Returns:
            List of dicts with aviso data and ``confirmado`` status.
        """
        avisos = await self.repo.list_visibles(
            usuario_id=usuario_id,
            roles=roles,
            materia_ids=materia_ids,
            cohorte_ids=cohorte_ids,
        )

        results = []
        for aviso in avisos:
            ack = await self.repo.get_ack_status(aviso.id, usuario_id)
            results.append({
                "id": aviso.id,
                "alcance": aviso.alcance,
                "severidad": aviso.severidad,
                "titulo": aviso.titulo,
                "cuerpo": aviso.cuerpo,
                "inicio_en": aviso.inicio_en,
                "fin_en": aviso.fin_en,
                "orden": aviso.orden,
                "activo": aviso.activo,
                "requiere_ack": aviso.requiere_ack,
                "confirmado": ack is not None,
                "confirmado_at": ack.confirmado_at if ack is not None else None,
            })
        return results

    # ── Confirmar lectura ────────────────────────────────────────────────

    async def confirmar_lectura(
        self, aviso_id: uuid.UUID, usuario_id: uuid.UUID,
    ) -> dict:
        """Confirm acknowledgment of an aviso.

        Args:
            aviso_id: UUID of the aviso.
            usuario_id: UUID of the user confirming.

        Returns:
            Dict with confirmation result.

        Raises:
            ValueError: If the aviso does not require ack or is deleted.
        """
        aviso = await self.repo.get(aviso_id, include_deleted=True)
        if aviso is None:
            raise ValueError("Aviso no encontrado")
        if aviso.deleted_at is not None:
            raise ValueError("no se puede confirmar un aviso eliminado")
        if not aviso.requiere_ack:
            raise ValueError("el aviso no requiere confirmación")

        ack = await self.repo.confirmar_ack(aviso_id, usuario_id)

        await audit(
            db=self.session,
            accion=AUDIT_AVISO_CONFIRMAR,
            actor_id=usuario_id,
            tenant_id=self.tenant_id,
            detalle={
                "aviso_id": str(aviso_id),
            },
        )

        return {
            "mensaje": "Lectura confirmada",
            "confirmado_at": ack.confirmado_at,
        }

    # ── Validaciones ─────────────────────────────────────────────────────

    def _validar_alcance(
        self,
        alcance: str,
        materia_id: uuid.UUID | None,
        cohorte_id: uuid.UUID | None,
    ) -> None:
        """Validate alcance consistency with materia_id/cohorte_id."""
        if alcance == "PorMateria" and materia_id is None:
            raise ValueError("materia_id es requerido para alcance PorMateria")
        if alcance == "PorCohorte" and cohorte_id is None:
            raise ValueError("cohorte_id es requerido para alcance PorCohorte")

    def _validar_fechas(
        self,
        inicio_en: datetime,
        fin_en: datetime | None,
    ) -> None:
        """Validate that fin_en is after inicio_en if provided."""
        if fin_en is not None and fin_en <= inicio_en:
            raise ValueError("fin_en debe ser posterior a inicio_en")

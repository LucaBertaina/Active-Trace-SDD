"""TareaService — business logic for internal task management.

Handles task creation, state transitions (Pendiente → En progreso → Resuelta),
delegation tracking, comments, and audit logging.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoTarea
from app.models.tarea import ComentarioTarea, Tarea
from app.repositories.tarea_repository import (
    ComentarioTareaRepository,
    TareaRepository,
)
from app.schemas.tarea import TareaCreateSchema, TareaUpdateSchema
from app.services.audit_service import (
    AUDIT_TAREA_ACTUALIZAR_ESTADO,
    AUDIT_TAREA_COMENTAR,
    AUDIT_TAREA_CREAR,
    AUDIT_TAREA_DELEGAR,
    audit,
)

# ── Valid state transitions (D3) ─────────────────────────────────────────────

_VALID_TRANSITIONS: dict[EstadoTarea, set[EstadoTarea]] = {
    EstadoTarea.PENDIENTE: {EstadoTarea.EN_PROGRESO, EstadoTarea.CANCELADA},
    EstadoTarea.EN_PROGRESO: {EstadoTarea.RESUELTA, EstadoTarea.PENDIENTE, EstadoTarea.CANCELADA},
    EstadoTarea.RESUELTA: {EstadoTarea.PENDIENTE},
    EstadoTarea.CANCELADA: {EstadoTarea.PENDIENTE},
}


class TareaService:
    """Business logic for tarea operations."""

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: uuid.UUID,
        usuario_actual: uuid.UUID,
    ) -> None:
        self.session = db
        self.tenant_id = tenant_id
        self.usuario_actual = usuario_actual
        self.repo = TareaRepository(db, tenant_id=tenant_id)
        self.comentario_repo = ComentarioTareaRepository(db, tenant_id=tenant_id)

    # ── Crear ─────────────────────────────────────────────────────────────

    async def crear(self, datos: TareaCreateSchema) -> Tarea:
        """Create a new tarea.

        Args:
            datos: Validated creation data.

        Returns:
            The persisted ``Tarea`` instance.

        Raises:
            ValueError: If business rules are violated.
        """
        tarea = Tarea(
            tenant_id=self.tenant_id,
            materia_id=datos.materia_id,
            asignado_a=datos.asignado_a,
            asignado_por=self.usuario_actual,
            estado=EstadoTarea.PENDIENTE,
            descripcion=datos.descripcion,
            contexto_id=datos.contexto_id,
        )
        created = await self.repo.create(tarea)

        await audit(
            db=self.session,
            accion=AUDIT_TAREA_CREAR,
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "tarea_id": str(created.id),
                "asignado_a": str(created.asignado_a),
                "accion": "crear",
            },
        )
        return created

    # ── Actualizar (estado y/o delegación) ────────────────────────────────

    async def actualizar(self, tarea_id: uuid.UUID, datos: TareaUpdateSchema) -> Tarea | None:
        """Update a tarea's state and/or delegated user.

        Handles:
        - State transitions (validated per D3 rules)
        - Delegation (reassigning to another user)
        - Both simultaneously (state + delegation in one call)

        Args:
            tarea_id: UUID of the tarea to update.
            datos: Validated update data.

        Returns:
            The updated ``Tarea``, or ``None`` if not found.

        Raises:
            ValueError: If the state transition is invalid.
        """
        tarea = await self.repo.get(tarea_id)
        if tarea is None:
            return None

        cambios = []

        # ── Delegación ──────────────────────────────────────────────────
        if datos.asignado_a is not None and datos.asignado_a != tarea.asignado_a:
            delegado_anterior = tarea.asignado_a
            tarea.asignado_a = datos.asignado_a
            cambios.append("delegar")

            await audit(
                db=self.session,
                accion=AUDIT_TAREA_DELEGAR,
                actor_id=self.usuario_actual,
                tenant_id=self.tenant_id,
                detalle={
                    "tarea_id": str(tarea_id),
                    "asignado_anterior": str(delegado_anterior),
                    "asignado_nuevo": str(datos.asignado_a),
                },
            )

        # ── Cambio de estado ────────────────────────────────────────────
        if datos.estado is not None and datos.estado != tarea.estado:
            if not self._validar_transicion(tarea.estado, datos.estado):
                raise ValueError(
                    f"Transición inválida: {tarea.estado.value} → {datos.estado.value}"
                )

            estado_anterior = tarea.estado
            tarea.estado = datos.estado
            cambios.append("estado")

            await audit(
                db=self.session,
                accion=AUDIT_TAREA_ACTUALIZAR_ESTADO,
                actor_id=self.usuario_actual,
                tenant_id=self.tenant_id,
                detalle={
                    "tarea_id": str(tarea_id),
                    "estado_anterior": estado_anterior.value,
                    "estado_nuevo": datos.estado.value,
                },
            )

        if cambios:
            updated = await self.repo.update(tarea)
            return updated

        return tarea

    # ── Validar transición de estado ─────────────────────────────────────

    @staticmethod
    def _validar_transicion(actual: EstadoTarea, nuevo: EstadoTarea) -> bool:
        """Validate state transition per D3 rules.

        Args:
            actual: Current state.
            nuevo: Desired new state.

        Returns:
            ``True`` if the transition is valid, ``False`` otherwise.
        """
        permitidos = _VALID_TRANSITIONS.get(actual, set())
        return nuevo in permitidos

    # ── Eliminar (soft-delete) ────────────────────────────────────────────

    async def eliminar(self, tarea_id: uuid.UUID) -> bool:
        """Soft-delete a tarea.

        Args:
            tarea_id: UUID of the tarea to delete.

        Returns:
            ``True`` if deleted, ``False`` if not found.
        """
        tarea = await self.repo.get(tarea_id)
        if tarea is None:
            return False

        await self.repo.soft_delete(tarea_id)

        await audit(
            db=self.session,
            accion="TAREA_ELIMINAR",
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "tarea_id": str(tarea_id),
                "accion": "eliminar",
            },
        )
        return True

    # ── Obtener con comentarios ──────────────────────────────────────────

    async def obtener(self, tarea_id: uuid.UUID) -> dict | None:
        """Get a single tarea with its comments.

        Args:
            tarea_id: UUID of the tarea.

        Returns:
            Dict with tarea data and ``comentarios`` list, or ``None`` if not found.
        """
        tarea = await self.repo.get(tarea_id)
        if tarea is None:
            return None

        comentarios = await self.comentario_repo.listar_por_tarea(tarea_id)

        return {
            "id": tarea.id,
            "tenant_id": tarea.tenant_id,
            "materia_id": tarea.materia_id,
            "asignado_a": tarea.asignado_a,
            "asignado_por": tarea.asignado_por,
            "estado": tarea.estado,
            "descripcion": tarea.descripcion,
            "contexto_id": tarea.contexto_id,
            "created_at": tarea.created_at,
            "updated_at": tarea.updated_at,
            "comentarios": [
                {
                    "id": c.id,
                    "tarea_id": c.tarea_id,
                    "autor_id": c.autor_id,
                    "texto": c.texto,
                    "created_at": c.created_at,
                }
                for c in comentarios
            ],
        }

    # ── Listar ────────────────────────────────────────────────────────────

    async def listar(
        self,
        asignado_a: uuid.UUID | None = None,
        estado: EstadoTarea | None = None,
        materia_id: uuid.UUID | None = None,
        asignado_por: uuid.UUID | None = None,
        q: str | None = None,
    ) -> list[dict]:
        """List tareas matching the provided filters.

        Args:
            asignado_a: Filter by assigned user.
            estado: Filter by state.
            materia_id: Filter by materia.
            asignado_por: Filter by assigning user.
            q: Free-text search on descripcion.

        Returns:
            List of dicts with tarea data.
        """
        tareas = await self.repo.listar(
            asignado_a=asignado_a,
            estado=estado,
            materia_id=materia_id,
            asignado_por=asignado_por,
            q=q,
        )

        return [
            {
                "id": t.id,
                "tenant_id": t.tenant_id,
                "materia_id": t.materia_id,
                "asignado_a": t.asignado_a,
                "asignado_por": t.asignado_por,
                "estado": t.estado,
                "descripcion": t.descripcion,
                "contexto_id": t.contexto_id,
                "created_at": t.created_at,
                "updated_at": t.updated_at,
            }
            for t in tareas
        ]

    # ── Agregar comentario ───────────────────────────────────────────────

    async def agregar_comentario(self, tarea_id: uuid.UUID, texto: str) -> ComentarioTarea:
        """Add a comment to a tarea.

        Args:
            tarea_id: UUID of the tarea.
            texto: Comment text.

        Returns:
            The created ``ComentarioTarea``.

        Raises:
            ValueError: If the tarea does not exist or is deleted.
        """
        tarea = await self.repo.get(tarea_id)
        if tarea is None:
            raise ValueError("Tarea no encontrada")

        comentario = ComentarioTarea(
            tenant_id=self.tenant_id,
            tarea_id=tarea_id,
            autor_id=self.usuario_actual,
            texto=texto,
        )
        created = await self.comentario_repo.create(comentario)

        await audit(
            db=self.session,
            accion=AUDIT_TAREA_COMENTAR,
            actor_id=self.usuario_actual,
            tenant_id=self.tenant_id,
            detalle={
                "tarea_id": str(tarea_id),
                "comentario_id": str(created.id),
            },
        )
        return created

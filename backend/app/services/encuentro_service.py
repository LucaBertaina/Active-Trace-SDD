"""EncuentroService — business logic for encuentro slot and instance management.

Implements:
- D1: Instance generation in the service, not the model.
- D3: Unique encuentros as SlotEncuentro with fecha_unica + cant_semanas=0.
- RN-14: Each instance has independent state.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import DiaSemana, EstadoEncuentro
from app.models.guardia import Guardia
from app.models.instancia_encuentro import InstanciaEncuentro
from app.models.slot_encuentro import SlotEncuentro
from app.repositories.instancia_encuentro_repository import (
    InstanciaEncuentroRepository,
)
from app.repositories.slot_encuentro_repository import SlotEncuentroRepository
from app.schemas.encuentro import (
    InstanciaEncuentroUpdate,
    SlotEncuentroCreate,
)
from app.services.audit_service import (
    AUDIT_ENCUENTRO_EXPORTAR_HTML,
    AUDIT_ENCUENTRO_INSTANCIA_MODIFICAR,
    AUDIT_ENCUENTRO_SLOT_CREAR,
    audit,
)

_MAX_SEMANAS = 52


class EncuentroService:
    """Service layer for Encuentro operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self.slot_repo = SlotEncuentroRepository(db, tenant_id=tenant_id)
        self.instancia_repo = InstanciaEncuentroRepository(db, tenant_id=tenant_id)
        self._tenant_id = tenant_id

    # ══════════════════════════════════════════════════════════════════════════
    # Slot creation
    # ══════════════════════════════════════════════════════════════════════════

    async def crear_slot_recurrente(
        self,
        data: SlotEncuentroCreate,
        actor_id: uuid.UUID,
    ) -> tuple[SlotEncuentro, list[InstanciaEncuentro]]:
        """Create a recurrent slot and generate N instances.

        Validates:
        - ``cant_semanas`` must be between 1 and 52.
        - ``fecha_inicio`` must not be in the past.
        - ``dia_semana`` must be set.

        Returns:
            Tuple of (slot, list_of_instances).
        """
        if not (1 <= data.cant_semanas <= _MAX_SEMANAS):
            raise ValueError(
                f"cant_semanas must be between 1 and {_MAX_SEMANAS}, "
                f"got {data.cant_semanas}"
            )
        if data.dia_semana is None:
            raise ValueError("dia_semana is required for recurrent slots")
        if data.fecha_inicio is None:
            raise ValueError("fecha_inicio is required for recurrent slots")

        today = date.today()
        if data.fecha_inicio < today:
            raise ValueError("fecha_inicio cannot be in the past")

        slot = SlotEncuentro(
            tenant_id=self._tenant_id,
            asignacion_id=data.asignacion_id,
            materia_id=data.materia_id,
            titulo=data.titulo,
            hora=data.hora,
            dia_semana=data.dia_semana,
            fecha_inicio=data.fecha_inicio,
            cant_semanas=data.cant_semanas,
            fecha_unica=None,
            meet_url=data.meet_url,
            vig_desde=data.vig_desde or datetime.now(timezone.utc),
            vig_hasta=data.vig_hasta,
            comentario=data.comentario,
        )
        slot = await self.slot_repo.create(slot)

        # Generate N instances
        instancias = await self._generar_instancias(
            slot=slot, fecha_inicio=data.fecha_inicio, count=data.cant_semanas,
        )

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_ENCUENTRO_SLOT_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "slot_id": str(slot.id),
                "tipo": "recurrente",
                "cant_semanas": data.cant_semanas,
                "instancias_generadas": len(instancias),
            },
        )

        return slot, instancias

    async def crear_slot_unico(
        self,
        data: SlotEncuentroCreate,
        actor_id: uuid.UUID,
    ) -> tuple[SlotEncuentro, list[InstanciaEncuentro]]:
        """Create a unique encuentro slot and generate 1 instance.

        Validates:
        - ``fecha_unica`` must be set.
        - ``fecha_unica`` must not be in the past.
        """
        if data.fecha_unica is None:
            raise ValueError("fecha_unica is required for unique slots")

        today = date.today()
        if data.fecha_unica < today:
            raise ValueError("fecha_unica cannot be in the past")

        slot = SlotEncuentro(
            tenant_id=self._tenant_id,
            asignacion_id=data.asignacion_id,
            materia_id=data.materia_id,
            titulo=data.titulo,
            hora=data.hora,
            dia_semana=None,
            fecha_inicio=data.fecha_unica,
            cant_semanas=0,
            fecha_unica=data.fecha_unica,
            meet_url=data.meet_url,
            vig_desde=data.vig_desde or datetime.now(timezone.utc),
            vig_hasta=data.vig_hasta,
            comentario=data.comentario,
        )
        slot = await self.slot_repo.create(slot)

        # Generate 1 instance
        instancia = InstanciaEncuentro(
            tenant_id=self._tenant_id,
            slot_id=slot.id,
            materia_id=data.materia_id,
            fecha=data.fecha_unica,
            hora=data.hora,
            titulo=data.titulo,
            estado=EstadoEncuentro.PROGRAMADO,
            meet_url=data.meet_url,
        )
        instancia = await self.instancia_repo.create(instancia)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_ENCUENTRO_SLOT_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "slot_id": str(slot.id),
                "tipo": "unico",
                "instancias_generadas": 1,
            },
        )

        return slot, [instancia]

    async def _generar_instancias(
        self,
        slot: SlotEncuentro,
        fecha_inicio: date,
        count: int,
    ) -> list[InstanciaEncuentro]:
        """Generate N weekly instances from a recurrent slot."""
        instancias: list[InstanciaEncuentro] = []
        for i in range(count):
            instancia_fecha = fecha_inicio + timedelta(weeks=i)
            instancia = InstanciaEncuentro(
                tenant_id=self._tenant_id,
                slot_id=slot.id,
                materia_id=slot.materia_id,
                fecha=instancia_fecha,
                hora=slot.hora,
                titulo=slot.titulo,
                estado=EstadoEncuentro.PROGRAMADO,
                meet_url=slot.meet_url,
            )
            instancia = await self.instancia_repo.create(instancia)
            instancias.append(instancia)
        return instancias

    # ══════════════════════════════════════════════════════════════════════════
    # Read operations
    # ══════════════════════════════════════════════════════════════════════════

    async def obtener_slot_con_instancias(
        self,
        slot_id: uuid.UUID,
    ) -> tuple[SlotEncuentro, list[InstanciaEncuentro]] | None:
        """Return a slot with its instances, or None if not found."""
        slot = await self.slot_repo.get(slot_id)
        if slot is None:
            return None
        instancias = await self.instancia_repo.get_by_slot(slot_id)
        return slot, instancias

    async def listar_slots_por_materia(
        self,
        materia_id: uuid.UUID,
    ) -> list[SlotEncuentro]:
        """Return all slots for a materia."""
        return await self.slot_repo.get_by_materia(materia_id)

    async def listar_instancias_por_materia(
        self,
        materia_id: uuid.UUID,
        estado: EstadoEncuentro | None = None,
    ) -> list[InstanciaEncuentro]:
        """Return all instances for a materia, optionally filtered by estado."""
        instancias = await self.instancia_repo.get_by_materia(materia_id)
        if estado is not None:
            instancias = [i for i in instancias if i.estado == estado]
        return instancias

    async def listar_instancias_por_slot(
        self,
        slot_id: uuid.UUID,
    ) -> list[InstanciaEncuentro]:
        """Return all instances for a slot."""
        return await self.instancia_repo.get_by_slot(slot_id)

    async def obtener_instancia(
        self,
        instancia_id: uuid.UUID,
    ) -> InstanciaEncuentro | None:
        """Return a single instance by id, or None if not found."""
        return await self.instancia_repo.get(instancia_id)

    # ══════════════════════════════════════════════════════════════════════════
    # Update operations
    # ══════════════════════════════════════════════════════════════════════════

    async def actualizar_instancia(
        self,
        instancia_id: uuid.UUID,
        data: InstanciaEncuentroUpdate,
        actor_id: uuid.UUID,
    ) -> InstanciaEncuentro:
        """Update an instance's state and/or metadata.

        Raises:
            HTTPException(404): if instance not found.
        """
        instancia = await self.instancia_repo.get(instancia_id)
        if instancia is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Instance not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(instancia, field, value)

        result = await self.instancia_repo.update(instancia)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_ENCUENTRO_INSTANCIA_MODIFICAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=instancia.materia_id,
            detalle={
                "instancia_id": str(instancia_id),
                "cambios": update_data,
            },
        )

        return result

    # ══════════════════════════════════════════════════════════════════════════
    # Soft-delete
    # ══════════════════════════════════════════════════════════════════════════

    async def eliminar_slot(self, slot_id: uuid.UUID) -> None:
        """Soft-delete a slot.

        Instances are preserved but their slot_id reference becomes
        orphaned (the FK has ondelete=SET NULL, but the instances
        themselves are not deleted).

        Raises:
            HTTPException(404): if slot not found.
        """
        slot = await self.slot_repo.get(slot_id)
        if slot is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Slot not found",
            )
        await self.slot_repo.soft_delete(slot_id)

    # ══════════════════════════════════════════════════════════════════════════
    # Export HTML (Task 7)
    # ══════════════════════════════════════════════════════════════════════════

    async def generar_bloque_html(
        self,
        materia_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> str:
        """Generate an HTML block with the encuentro calendar for a materia.

        The HTML uses a responsive table with inline CSS, ready to be
        embedded in an LMS (D5: f-string template for v1).

        Returns:
            The HTML string.
        """
        instancias = await self.instancia_repo.get_by_materia(materia_id)
        slot = await self.slot_repo.get_by_materia(materia_id)

        # Build HTML
        rows = ""
        for inst in instancias:
            meet_link = (
                f'<a href="{inst.meet_url}" target="_blank">{inst.meet_url}</a>'
                if inst.meet_url else "—"
            )
            video_link = (
                f'<a href="{inst.video_url}" target="_blank">{inst.video_url}</a>'
                if inst.video_url else "—"
            )
            rows += (
                f"<tr>"
                f"<td>{inst.fecha.isoformat()}</td>"
                f"<td>{inst.hora.isoformat()[:5]}</td>"
                f"<td>{inst.titulo}</td>"
                f"<td>{meet_link}</td>"
                f"<td>{video_link}</td>"
                f"<td>{inst.estado.value}</td>"
                f"</tr>\n"
            )

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  .encuentros-table {{
      width: 100%;
      border-collapse: collapse;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      font-size: 14px;
  }}
  .encuentros-table th {{
      background-color: #1a73e8;
      color: white;
      padding: 10px 12px;
      text-align: left;
      font-weight: 600;
  }}
  .encuentros-table td {{
      padding: 8px 12px;
      border-bottom: 1px solid #e0e0e0;
  }}
  .encuentros-table tr:hover {{
      background-color: #f5f5f5;
  }}
  .encuentros-table a {{
      color: #1a73e8;
      text-decoration: none;
  }}
  .encuentros-table a:hover {{
      text-decoration: underline;
  }}
  .empty-state {{
      padding: 20px;
      text-align: center;
      color: #666;
      font-style: italic;
  }}
</style>
</head>
<body>
<h3>Calendario de Encuentros</h3>
<table class="encuentros-table">
<thead>
<tr>
  <th>Fecha</th>
  <th>Hora</th>
  <th>Título</th>
  <th>Enlace Meet</th>
  <th>Grabación</th>
  <th>Estado</th>
</tr>
</thead>
<tbody>
{rows if rows else '<tr><td colspan="6" class="empty-state">No hay encuentros programados</td></tr>'}
</tbody>
</table>
</body>
</html>"""

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_ENCUENTRO_EXPORTAR_HTML,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=materia_id,
            detalle={
                "materia_id": str(materia_id),
                "cantidad_instancias": len(instancias),
            },
        )

        return html


__all__ = ["EncuentroService"]

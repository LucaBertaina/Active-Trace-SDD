"""EvaluacionService — business logic for evaluation calls, reservations,
padron import, and result registration.

Implements the core FL-07 flow:
1. Create convocatoria (Evaluacion + TurnoEvaluacion)
2. Import convened students (PadronColoquio)
3. Reserve/cancel turno (with cupo verification via SELECT FOR UPDATE)
4. Register results (batch upsert)
5. Consolidated metrics and agenda
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoReserva, TipoEvaluacion
from app.models.evaluacion import Evaluacion
from app.models.padron_coloquio import PadronColoquio
from app.models.reserva_evaluacion import ReservaEvaluacion
from app.models.resultado_evaluacion import ResultadoEvaluacion
from app.models.turno_evaluacion import TurnoEvaluacion
from app.models.user import User
from app.repositories.evaluacion_repository import EvaluacionRepository
from app.repositories.padron_coloquio_repository import PadronColoquioRepository
from app.repositories.reserva_evaluacion_repository import (
    ReservaEvaluacionRepository,
)
from app.repositories.resultado_evaluacion_repository import (
    ResultadoEvaluacionRepository,
)
from app.repositories.turno_evaluacion_repository import TurnoEvaluacionRepository
from app.repositories.user_repository import UserRepository
from app.services.audit_service import (
    AUDIT_COLOQUIO_CONVOCATORIA_CREAR,
    AUDIT_COLOQUIO_RESERVA_CANCELAR,
    AUDIT_COLOQUIO_RESERVA_CREAR,
    AUDIT_COLOQUIO_RESULTADO_REGISTRAR,
    audit,
)
from app.schemas.coloquio import EvaluacionCreate, TurnoCreate


class EvaluacionService:
    """Service layer for evaluation (coloquio) operations."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID) -> None:
        self.db = db
        self._tenant_id = tenant_id
        self.evaluacion_repo = EvaluacionRepository(db, tenant_id=tenant_id)
        self.turno_repo = TurnoEvaluacionRepository(db, tenant_id=tenant_id)
        self.reserva_repo = ReservaEvaluacionRepository(db, tenant_id=tenant_id)
        self.resultado_repo = ResultadoEvaluacionRepository(db, tenant_id=tenant_id)
        self.padron_repo = PadronColoquioRepository(db, tenant_id=tenant_id)
        self.user_repo = UserRepository(db, tenant_id=tenant_id)

    # ══════════════════════════════════════════════════════════════════════════
    # Convocatorias
    # ══════════════════════════════════════════════════════════════════════════

    async def crear_convocatoria(
        self,
        data: EvaluacionCreate,
        actor_id: uuid.UUID,
    ) -> Evaluacion:
        """Create an evaluacion with its turnos in a single transaction.

        Raises:
            HTTPException(422): if no turnos are provided.
        """
        if not data.turnos:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least one turno is required",
            )

        evaluacion = Evaluacion(
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            cohorte_id=data.cohorte_id,
            tipo=data.tipo,
            instancia=data.instancia,
            dias_disponibles=data.dias_disponibles,
        )
        evaluacion = await self.evaluacion_repo.create(evaluacion)

        turnos = []
        for t in data.turnos:
            turno = TurnoEvaluacion(
                tenant_id=self._tenant_id,
                evaluacion_id=evaluacion.id,
                fecha_hora=t.fecha_hora,
                cupo_maximo=t.cupo_maximo,
            )
            turnos.append(turno)

        await self.turno_repo.bulk_create(turnos)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_COLOQUIO_CONVOCATORIA_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=data.materia_id,
            detalle={
                "evaluacion_id": str(evaluacion.id),
                "tipo": data.tipo.value,
                "instancia": data.instancia,
                "turnos_generados": len(turnos),
            },
        )

        return evaluacion

    async def listar_convocatorias(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        tipo: TipoEvaluacion | None = None,
    ) -> list[dict]:
        """List evaluaciones with operational metrics.

        Each item includes: convocados count, active reservations, free slots.
        """
        evaluaciones = await self.evaluacion_repo.get_many_filtered(
            materia_id=materia_id,
            cohorte_id=cohorte_id,
            tipo=tipo,
        )

        result = []
        for ev in evaluaciones:
            turnos = await self.turno_repo.get_by_evaluacion(ev.id)
            convocados = await self.padron_repo.count_by_evaluacion(ev.id)

            reservas_activas = 0
            cupos_totales = 0
            for turno in turnos:
                cupos_totales += turno.cupo_maximo
                reservas_activas += await self.reserva_repo.count_activas_by_turno(
                    turno.id,
                )

            result.append({
                "id": ev.id,
                "materia_id": ev.materia_id,
                "cohorte_id": ev.cohorte_id,
                "tipo": ev.tipo,
                "instancia": ev.instancia,
                "dias_disponibles": ev.dias_disponibles,
                "created_at": ev.created_at,
                "convocados": convocados,
                "reservas_activas": reservas_activas,
                "cupos_libres": cupos_totales - reservas_activas,
            })

        return result

    async def obtener_convocatoria(self, evaluacion_id: uuid.UUID) -> Evaluacion:
        """Get a single evaluacion with its turnos.

        Raises:
            HTTPException(404): if not found.
        """
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        # Attach turnos with ocupacion info
        turnos = await self.turno_repo.get_by_evaluacion(evaluacion_id)
        turnos_con_ocupacion = []
        for t in turnos:
            ocupados = await self.reserva_repo.count_activas_by_turno(t.id)
            turnos_con_ocupacion.append({
                "id": t.id,
                "evaluacion_id": t.evaluacion_id,
                "fecha_hora": t.fecha_hora,
                "cupo_maximo": t.cupo_maximo,
                "cupos_ocupados": ocupados,
                "created_at": t.created_at,
                "deleted_at": t.deleted_at,
            })
        evaluacion.turnos = turnos_con_ocupacion  # type: ignore[attr-defined]
        return evaluacion

    # ══════════════════════════════════════════════════════════════════════════
    # Padron Coloquio (convocados)
    # ══════════════════════════════════════════════════════════════════════════

    async def importar_convocados(
        self,
        evaluacion_id: uuid.UUID,
        alumno_ids: list[uuid.UUID],
    ) -> int:
        """Import students into the evaluacion's padron, ignoring duplicates.

        Validates that all alumno_ids correspond to existing User records.

        Returns the number of new records created.

        Raises:
            HTTPException(422): if an alumno_id does not exist.
        """
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        # Validate all alumno_ids exist
        for alumno_id in alumno_ids:
            user = await self.user_repo.find_by_id(alumno_id)
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"User {alumno_id} not found",
                )

        entries = []
        for alumno_id in alumno_ids:
            entry = PadronColoquio(
                tenant_id=self._tenant_id,
                evaluacion_id=evaluacion_id,
                alumno_id=alumno_id,
            )
            entries.append(entry)

        created = await self.padron_repo.bulk_create(entries)
        return len(created)

    async def listar_convocados(
        self,
        evaluacion_id: uuid.UUID,
    ) -> list[dict]:
        """List convened students for an evaluacion with user data."""
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        padron_entries = await self.padron_repo.get_by_evaluacion(evaluacion_id)

        result = []
        for entry in padron_entries:
            user = await self.user_repo.find_by_id(entry.alumno_id)
            result.append({
                "id": entry.id,
                "alumno_id": entry.alumno_id,
                "nombre": user.nombre if user else "",
                "apellidos": user.apellidos if user else "",
                "email": user.email if user else "",
                "created_at": entry.created_at,
            })

        return result

    async def eliminar_convocado(
        self,
        evaluacion_id: uuid.UUID,
        alumno_id: uuid.UUID,
    ) -> None:
        """Soft-delete a convened student from an evaluacion.

        Raises:
            HTTPException(404): if the convocado is not found.
        """
        deleted = await self.padron_repo.delete_convocado(evaluacion_id, alumno_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Convocado not found",
            )

    # ══════════════════════════════════════════════════════════════════════════
    # Reservas
    # ══════════════════════════════════════════════════════════════════════════

    async def reservar_turno(
        self,
        evaluacion_id: uuid.UUID,
        turno_id: uuid.UUID,
        alumno_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> ReservaEvaluacion:
        """Reserve a turno for an alumno with cupo verification.

        Validates:
        1. Alumno is convened (in PadronColoquio).
        2. Turno has available cupo (SELECT FOR UPDATE).
        3. Alumno does not have another active reservation in same evaluacion.

        Raises:
            HTTPException(403): if alumno is not convened.
            HTTPException(409): if no cupo available or double reservation.
        """
        # Check evaluacion exists
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        # Check alumno is convened
        if not await self.padron_repo.exists(evaluacion_id, alumno_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Alumno is not convened to this evaluacion",
            )

        # Check no existing active reservation in same evaluacion
        existing = await self.reserva_repo.get_by_alumno_y_evaluacion(
            alumno_id, evaluacion_id, solo_activa=True,
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Alumno already has an active reservation in this evaluacion",
            )

        # Lock turno and check cupo (within transaction)
        turno = await self.turno_repo.get_with_lock(turno_id)
        if turno is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Turno not found",
            )

        ocupados = await self.reserva_repo.count_activas_by_turno(turno_id)
        if ocupados >= turno.cupo_maximo:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No available cupo in this turno",
            )

        reserva = ReservaEvaluacion(
            tenant_id=self._tenant_id,
            turno_id=turno_id,
            alumno_id=alumno_id,
            estado=EstadoReserva.ACTIVA,
        )
        reserva = await self.reserva_repo.create(reserva)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_COLOQUIO_RESERVA_CREAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=evaluacion.materia_id,
            detalle={
                "reserva_id": str(reserva.id),
                "evaluacion_id": str(evaluacion_id),
                "turno_id": str(turno_id),
                "alumno_id": str(alumno_id),
            },
        )

        return reserva

    async def cancelar_reserva(
        self,
        reserva_id: uuid.UUID,
        alumno_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> ReservaEvaluacion:
        """Cancel a reservation (set state to Cancelada).

        Validates ownership: only the student who made the reservation can cancel.

        Raises:
            HTTPException(404): if not found.
            HTTPException(403): if the reservation belongs to another student.
        """
        reserva = await self.reserva_repo.get(reserva_id)
        if reserva is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reserva not found",
            )

        if reserva.alumno_id != alumno_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot cancel a reservation owned by another student",
            )

        reserva = await self.reserva_repo.cancel(reserva_id)

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_COLOQUIO_RESERVA_CANCELAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "reserva_id": str(reserva_id),
                "alumno_id": str(alumno_id),
            },
        )

        return reserva  # type: ignore[return-value]

    async def listar_disponibles_para_alumno(
        self,
        alumno_id: uuid.UUID,
    ) -> list[dict]:
        """List evaluaciones where the student is convened and has available turnos."""
        # Get all padron entries for this student
        from app.models.padron_coloquio import PadronColoquio
        from sqlalchemy import select

        query = select(PadronColoquio).where(
            PadronColoquio.alumno_id == alumno_id,
            PadronColoquio.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        padron_entries = list(result.unique().scalars().all())

        disponibles = []
        for entry in padron_entries:
            evaluacion = await self.evaluacion_repo.get(entry.evaluacion_id)
            if evaluacion is None:
                continue

            # Check if student already has a reservation in this evaluacion
            existing = await self.reserva_repo.get_by_alumno_y_evaluacion(
                alumno_id, entry.evaluacion_id, solo_activa=True,
            )
            if existing:
                continue

            turnos = await self.turno_repo.get_by_evaluacion(entry.evaluacion_id)
            turnos_con_cupo = []
            for t in turnos:
                ocupados = await self.reserva_repo.count_activas_by_turno(t.id)
                if ocupados < t.cupo_maximo:
                    turnos_con_cupo.append({
                        "id": t.id,
                        "fecha_hora": t.fecha_hora,
                        "cupo_maximo": t.cupo_maximo,
                        "cupos_ocupados": ocupados,
                    })

            if turnos_con_cupo:
                disponibles.append({
                    "id": evaluacion.id,
                    "materia_id": evaluacion.materia_id,
                    "cohorte_id": evaluacion.cohorte_id,
                    "tipo": evaluacion.tipo,
                    "instancia": evaluacion.instancia,
                    "dias_disponibles": evaluacion.dias_disponibles,
                    "turnos": turnos_con_cupo,
                })

        return disponibles

    # ══════════════════════════════════════════════════════════════════════════
    # Resultados
    # ══════════════════════════════════════════════════════════════════════════

    async def registrar_resultados(
        self,
        evaluacion_id: uuid.UUID,
        items: list[dict],
        actor_id: uuid.UUID,
    ) -> int:
        """Register results in batch with upsert.

        Validates each alumno has or had a reservation in the evaluacion.

        Returns the number of results registered/updated.

        Raises:
            HTTPException(422): if an alumno has no reservation.
        """
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        count = 0
        for item in items:
            alumno_id = item["alumno_id"]
            nota_final = item["nota_final"]

            # Check if alumno has or had a reservation in this evaluacion
            reservas = await self.reserva_repo.get_by_alumno_y_evaluacion(
                alumno_id, evaluacion_id, solo_activa=False,
            )
            if not reservas:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Alumno {alumno_id} has no reservation in this evaluacion",
                )

            await self.resultado_repo.upsert(evaluacion_id, alumno_id, nota_final)
            count += 1

        # Audit
        await audit(
            db=self.db,
            accion=AUDIT_COLOQUIO_RESULTADO_REGISTRAR,
            actor_id=actor_id,
            tenant_id=self._tenant_id,
            materia_id=evaluacion.materia_id,
            detalle={
                "evaluacion_id": str(evaluacion_id),
                "resultados_registrados": count,
            },
            filas_afectadas=count,
        )

        return count

    async def obtener_resultados(
        self,
        evaluacion_id: uuid.UUID,
    ) -> list[dict]:
        """Get all results for an evaluacion with alumno data."""
        evaluacion = await self.evaluacion_repo.get(evaluacion_id)
        if evaluacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Evaluacion not found",
            )

        resultados = await self.resultado_repo.get_by_evaluacion(evaluacion_id)

        items = []
        for r in resultados:
            user = await self.user_repo.find_by_id(r.alumno_id)
            items.append({
                "id": r.id,
                "evaluacion_id": r.evaluacion_id,
                "alumno_id": r.alumno_id,
                "nota_final": r.nota_final,
                "nombre": user.nombre if user else "",
                "apellidos": user.apellidos if user else "",
                "created_at": r.created_at,
            })

        return items

    # ══════════════════════════════════════════════════════════════════════════
    # Metricas
    # ══════════════════════════════════════════════════════════════════════════

    async def obtener_metricas(self) -> dict:
        """Get consolidated metrics for the tenant's evaluacion module."""
        total_alumnos = await self.padron_repo.count_alumnos_activos()
        instancias_activas = await self.evaluacion_repo.count_evaluaciones_activas()
        reservas_activas = await self.reserva_repo.count_reservas_activas()
        notas_registradas = await self.resultado_repo.count_resultados()

        return {
            "total_alumnos": total_alumnos,
            "instancias_activas": instancias_activas,
            "reservas_activas": reservas_activas,
            "notas_registradas": notas_registradas,
        }

    # ══════════════════════════════════════════════════════════════════════════
    # Agenda
    # ══════════════════════════════════════════════════════════════════════════

    async def obtener_agenda(
        self,
        *,
        materia_id: uuid.UUID | None = None,
        fecha_desde: str | None = None,
        fecha_hasta: str | None = None,
        estado: EstadoReserva | None = None,
    ) -> list[dict]:
        """Get consolidated agenda of reservations with details.

        Returns a list of agenda items with alumno, materia, evaluacion info.
        """
        reservas = await self.reserva_repo.get_many_con_detalle(
            materia_id=materia_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            estado=estado,
        )

        items = []
        for r in reservas:
            from app.models.evaluacion import Evaluacion
            from app.models.turno_evaluacion import TurnoEvaluacion
            from sqlalchemy import select as sa_select

            # Get turno info
            turno_query = sa_select(TurnoEvaluacion).where(TurnoEvaluacion.id == r.turno_id)
            turno_result = await self.db.execute(turno_query)
            turno = turno_result.unique().scalar_one_or_none()

            fecha_hora = turno.fecha_hora if turno else None

            # Get evaluacion info
            evaluacion = None
            if turno:
                ev_query = sa_select(Evaluacion).where(Evaluacion.id == turno.evaluacion_id)
                ev_result = await self.db.execute(ev_query)
                evaluacion = ev_result.unique().scalar_one_or_none()

            # Get alumno info
            user = await self.user_repo.find_by_id(r.alumno_id)

            items.append({
                "id": r.id,
                "turno_id": r.turno_id,
                "alumno_id": r.alumno_id,
                "estado": r.estado,
                "fecha_hora": fecha_hora,
                "materia_nombre": "",
                "instancia": evaluacion.instancia if evaluacion else "",
                "tipo": evaluacion.tipo.value if evaluacion else "",
                "alumno_nombre": user.nombre if user else "",
                "alumno_apellidos": user.apellidos if user else "",
                "created_at": r.created_at,
            })

        return items


__all__ = ["EvaluacionService"]

"""EquipoService — high-level orchestration for team operations.

Provides team-level operations: view "my teams", batch assign, clone between
cohorts, update validity period, and export to .xlsx. Delegates persistence
to ``AsignacionRepository`` and individual assignment logic to
``AsignacionService``.
"""

from __future__ import annotations

import uuid
from datetime import date
from io import BytesIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asignacion import Asignacion
from app.repositories.asignacion_repository import AsignacionRepository
from app.services.asignacion_service import AsignacionService


class EquipoService:
    """Service for team-level assignment operations.

    Usage::

        service = EquipoService(session, tenant_id=tenant.id)
        teams = await service.mis_equipos(usuario_id=user.id, vigente=True)
    """

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._repo = AsignacionRepository(session, tenant_id=tenant_id)
        self._asignacion_service = AsignacionService(session, tenant_id=tenant_id)
        self._session = session
        self._tenant_id = tenant_id

    # ── Read operations ──────────────────────────────────────────────────

    async def mis_equipos(
        self,
        usuario_id: uuid.UUID,
        *,
        vigente: bool | None = None,
        materia_id: uuid.UUID | None = None,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        rol_id: uuid.UUID | None = None,
    ) -> list[Asignacion]:
        """Return the user's assignments with optional filters.

        Delegates to ``AsignacionService.listar()`` which already computes
        ``estado_vigencia`` for each result.

        Args:
            usuario_id: The authenticated user.
            vigente: Filter by validity.
            materia_id: Filter by subject.
            carrera_id: Filter by program.
            cohorte_id: Filter by cohort.
            rol_id: Filter by role.

        Returns:
            List of ``Asignacion`` with computed ``estado_vigencia``.
        """
        return await self._asignacion_service.listar(
            usuario_id=usuario_id,
            materia_id=materia_id,
            carrera_id=carrera_id,
            cohorte_id=cohorte_id,
            rol_id=rol_id,
            vigente=vigente,
        )

    async def obtener_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
    ) -> list[Asignacion]:
        """Return all assignments for a specific team tuple.

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.

        Returns:
            List of ``Asignacion`` with computed ``estado_vigencia``.
        """
        results = await self._repo.get_equipo(materia_id, carrera_id, cohorte_id)
        for a in results:
            self._asignacion_service._set_vigencia(a)
        return results

    # ── Write operations ─────────────────────────────────────────────────

    async def asignacion_masiva(
        self,
        usuario_ids: list[uuid.UUID],
        rol_id: uuid.UUID,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
        comisiones: list[str] | None = None,
        responsable_id: uuid.UUID | None = None,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> list[Asignacion]:
        """Batch assign multiple users to a team in one transaction.

        Validates that all users exist in the tenant before creating any
        assignments. If any user is invalid, raises ``ValueError`` and no
        assignments are persisted.

        Args:
            usuario_ids: List of user UUIDs to assign.
            rol_id: Role UUID for all assignments.
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.
            comisiones: Optional commission/group identifiers.
            responsable_id: Optional supervisor UUID.
            desde: Start date (defaults to today).
            hasta: Optional end date.

        Returns:
            List of created ``Asignacion`` with computed ``estado_vigencia``.

        Raises:
            ValueError: If any ``usuario_id`` does not exist in the tenant.
        """
        # ── Validate users exist in tenant ───────────────────────────
        valid_ids = await self._repo.validate_usuarios_en_tenant(usuario_ids)
        invalid = set(usuario_ids) - valid_ids
        if invalid:
            raise ValueError(f"Usuarios no encontrados: {invalid}")

        if not desde:
            desde = date.today()

        # ── Build and persist ────────────────────────────────────────
        asignaciones = [
            Asignacion(
                tenant_id=self._tenant_id,
                usuario_id=uid,
                rol_id=rol_id,
                materia_id=materia_id,
                carrera_id=carrera_id,
                cohorte_id=cohorte_id,
                comisiones=comisiones or [],
                responsable_id=responsable_id,
                desde=desde,
                hasta=hasta,
            )
            for uid in usuario_ids
        ]

        created = await self._repo.batch_create(asignaciones)
        for a in created:
            self._asignacion_service._set_vigencia(a)
        return created

    async def clonar_equipo(
        self,
        origen_materia_id: uuid.UUID,
        origen_carrera_id: uuid.UUID,
        origen_cohorte_id: uuid.UUID,
        destino_materia_id: uuid.UUID,
        destino_carrera_id: uuid.UUID,
        destino_cohorte_id: uuid.UUID,
        nuevo_desde: date,
        nuevo_hasta: date | None = None,
    ) -> list[Asignacion]:
        """Clone vigentes assignments from origin team to destination.

        Implements RN-12: only vigentes assignments are cloned, expired
        ones are skipped. The destination team must be empty (no existing
        assignments), otherwise a ``ValueError`` is raised.

        Args:
            origen_materia_id: Origin subject UUID.
            origen_carrera_id: Origin program UUID.
            origen_cohorte_id: Origin cohort UUID.
            destino_materia_id: Destination subject UUID.
            destino_carrera_id: Destination program UUID.
            destino_cohorte_id: Destination cohort UUID.
            nuevo_desde: New start date for cloned assignments.
            nuevo_hasta: New end date for cloned assignments.

        Returns:
            List of cloned ``Asignacion`` with computed ``estado_vigencia``.

        Raises:
            ValueError: If origin has no vigentes assignments.
            ValueError: If destination already has assignments.
        """
        # ── Validate origin has vigentes assignments ─────────────────
        origen = await self._repo.get_equipo(
            origen_materia_id, origen_carrera_id, origen_cohorte_id,
        )
        vigentes = [
            a for a in origen
            if self._asignacion_service._calcular_vigencia(a.desde, a.hasta) == "VIGENTE"
        ]
        if not vigentes:
            raise ValueError("El equipo origen no tiene asignaciones vigentes para clonar")

        # ── Validate destination is empty ────────────────────────────
        destino_count = await self._repo.count_equipo(
            destino_materia_id, destino_carrera_id, destino_cohorte_id,
        )
        if destino_count > 0:
            raise ValueError("El equipo destino ya tiene asignaciones")

        # ── Clone vigentes with new context ──────────────────────────
        nuevas = [
            Asignacion(
                tenant_id=self._tenant_id,
                usuario_id=a.usuario_id,
                rol_id=a.rol_id,
                materia_id=destino_materia_id,
                carrera_id=destino_carrera_id,
                cohorte_id=destino_cohorte_id,
                comisiones=a.comisiones,
                responsable_id=a.responsable_id,
                desde=nuevo_desde,
                hasta=nuevo_hasta,
            )
            for a in vigentes
        ]

        created = await self._repo.batch_create(nuevas)
        for a in created:
            self._asignacion_service._set_vigencia(a)
        return created

    async def actualizar_vigencia_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> int:
        """Update validity period for all assignments in a team.

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.
            desde: New start date (or ``None`` to preserve).
            hasta: New end date (or ``None`` to preserve).

        Returns:
            Number of affected assignments.
        """
        return await self._repo.update_vigencia_equipo(
            materia_id, carrera_id, cohorte_id, desde, hasta,
        )

    # ── Export ───────────────────────────────────────────────────────────

    async def exportar_equipo(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID,
        cohorte_id: uuid.UUID,
    ) -> bytes:
        """Export team data as a .xlsx workbook (bytes).

        Resolves user names and generates a formatted spreadsheet.

        Args:
            materia_id: Subject UUID.
            carrera_id: Program UUID.
            cohorte_id: Cohort UUID.

        Returns:
            .xlsx content as ``bytes``.
        """
        asignaciones = await self._repo.get_equipo(materia_id, carrera_id, cohorte_id)
        for a in asignaciones:
            self._asignacion_service._set_vigencia(a)

        # Resolve user names
        users = await self._resolve_user_names(asignaciones)

        return self._generar_xlsx_equipo(
            asignaciones, users,
            str(materia_id)[:8], str(carrera_id)[:8], str(cohorte_id)[:8],
        )

    async def _resolve_user_names(
        self, asignaciones: list[Asignacion],
    ) -> dict[uuid.UUID, str]:
        """Resolve user full names for a list of assignments.

        Returns a dict mapping ``usuario_id`` to ``"nombre apellidos"``.
        """
        from sqlalchemy import select

        from app.models.user import User

        user_ids = list({a.usuario_id for a in asignaciones})
        if not user_ids:
            return {}

        result = await self._session.execute(
            select(User.id, User.nombre, User.apellidos).where(User.id.in_(user_ids)),
        )
        return {
            row.id: f"{row.nombre} {row.apellidos}"
            for row in result.all()
        }

    @staticmethod
    def _generar_xlsx_equipo(
        asignaciones: list[Asignacion],
        users: dict[uuid.UUID, str],
        materia_str: str,
        carrera_str: str,
        cohorte_str: str,
    ) -> bytes:
        """Generate a formatted .xlsx workbook for team data.

        Args:
            asignaciones: List of team assignments.
            users: Dict mapping user_id to full name.
            materia_str: Short subject identifier.
            carrera_str: Short program identifier.
            cohorte_str: Short cohort identifier.

        Returns:
            .xlsx content as bytes.
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        ws = wb.active
        ws.title = "Equipo Docente"

        # ── Headers ──────────────────────────────────────────────────
        headers = [
            "Docente", "Rol", "Materia", "Carrera", "Cohorte",
            "Comisiones", "Desde", "Hasta", "Estado",
        ]
        bold_font = Font(bold=True)
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = bold_font

        # ── Data rows ──────────────────────────────────────────────
        for row_idx, a in enumerate(asignaciones, 2):
            nombre = users.get(a.usuario_id, str(a.usuario_id)[:8])
            ws.cell(row=row_idx, column=1, value=nombre)
            ws.cell(row=row_idx, column=2, value=str(a.rol_id)[:8])
            ws.cell(row=row_idx, column=3, value=materia_str)
            ws.cell(row=row_idx, column=4, value=carrera_str)
            ws.cell(row=row_idx, column=5, value=cohorte_str)
            ws.cell(row=row_idx, column=6, value=", ".join(a.comisiones) if a.comisiones else "")
            ws.cell(row=row_idx, column=7, value=a.desde.isoformat())
            ws.cell(row=row_idx, column=8, value=a.hasta.isoformat() if a.hasta else "")
            ws.cell(row=row_idx, column=9, value=getattr(a, "estado_vigencia", ""))

        # ── Auto-width columns ──────────────────────────────────────
        for col in range(1, len(headers) + 1):
            col_letter = chr(64 + col) if col <= 26 else "A"
            ws.column_dimensions[col_letter].width = 22

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()


__all__ = ["EquipoService"]

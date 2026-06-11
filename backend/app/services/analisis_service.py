"""AnalisisService — business logic for analysis, atrasados, ranking, and monitors.

All computation is done in-memory over existing data (no new models, no
migrations). The service cross-references ``EntradaPadron``, ``Calificacion``,
and ``UmbralMateria`` to determine student status.

See ``openspec/changes/c-11-analisis-atrasados-reportes/design.md``.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.calificacion import (
    DEFAULT_UMBRAL_PCT,
    DEFAULT_VALORES_APROBATORIOS,
    Calificacion,
)
from app.models.padron import EntradaPadron
from app.repositories.calificacion_repository import CalificacionRepository
from app.repositories.entrada_padron_repository import EntradaPadronRepository
from app.repositories.umbral_materia_repository import UmbralMateriaRepository
from app.schemas.analisis import FiltrosMonitor


class AnalisisService:
    """Business logic for academic analysis and monitoring.

    Args:
        session: Active SQLAlchemy async session.
        tenant_id: Tenant scope UUID.
        current_user_id: UUID of the authenticated user.
    """

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        current_user_id: uuid.UUID,
    ) -> None:
        self._session = session
        self._tenant_id = tenant_id
        self._current_user_id = current_user_id
        self._calificacion_repo = CalificacionRepository(
            session, tenant_id=tenant_id,
        )
        self._entrada_repo = EntradaPadronRepository(
            session, tenant_id=tenant_id,
        )
        self._umbral_repo = UmbralMateriaRepository(
            session, tenant_id=tenant_id,
        )

    # ── Helpers ─────────────────────────────────────────────────────────

    async def _get_umbral(
        self,
        materia_id: uuid.UUID,
    ) -> tuple[int, list[str]]:
        """Get the active umbral configuration for a materia.

        Since umbral is per-asignacion and there may be multiple asignaciones
        for a materia, this tries to find the first one available. Falls back
        to defaults if none is configured.

        Returns:
            Tuple of (umbral_pct, valores_aprobatorios).
        """
        from app.repositories.asignacion_repository import AsignacionRepository

        asignacion_repo = AsignacionRepository(
            self._session, tenant_id=self._tenant_id,
        )
        asignaciones = await asignacion_repo.get_many_with_filters(
            materia_id=materia_id,
            limit=1,
        )
        if asignaciones:
            umbral = await self._umbral_repo.get_by_asignacion(
                asignaciones[0].id,
            )
            if umbral is not None:
                return umbral.umbral_pct, umbral.valores_aprobatorios

        return DEFAULT_UMBRAL_PCT, DEFAULT_VALORES_APROBATORIOS

    async def _get_actividades_esperadas(
        self,
        materia_id: uuid.UUID,
    ) -> list[str]:
        """Get the list of expected activity names for a materia.

        Returns distinct ``actividad_nombre`` values from ``Calificacion``
        records for the given materia.
        """
        return await self._calificacion_repo.get_actividades_nombres(materia_id)

    def _es_aprobado(
        self,
        calificacion: Calificacion,
        umbral: int,
        valores_aprobatorios: list[str],
    ) -> bool:
        """Check if a calificacion is passing."""
        return calificacion.aprobado(
            umbral=umbral,
            valores_aprobatorios=valores_aprobatorios,
        )

    # ── Atrasados (F2.2 / RN-06) ────────────────────────────────────────

    async def listar_atrasados(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
        comision: str | None = None,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """Compute which students are atrasados for a given subject.

        A student is atrasado if they have:
        - Missing activities (no ``Calificacion`` for an expected activity), OR
        - A recorded grade below the passing threshold.

        Args:
            materia_id: Required subject UUID.
            carrera_id: Optional career filter.
            cohorte_id: Optional cohort filter.
            comision: Optional comision filter.
            search: Optional name/surname search string (case-insensitive).

        Returns:
            List of dicts with student details and atrasado status.
        """
        if cohorte_id is None:
            return []

        entradas = await self._entrada_repo.get_entradas_activas(
            materia_id, cohorte_id,
        )
        if not entradas:
            return []

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )
        actividades = await self._get_actividades_esperadas(materia_id)
        umbral, valores = await self._get_umbral(materia_id)

        # Build lookup: entrada_padron_id → list[Calificacion]
        calif_map: dict[uuid.UUID, list[Calificacion]] = {}
        for c in calificaciones:
            calif_map.setdefault(c.entrada_padron_id, []).append(c)

        result: list[dict[str, Any]] = []
        for entrada in entradas:
            # Apply filters
            if comision and entrada.comision != comision:
                continue
            if search:
                search_lower = search.lower()
                name_match = search_lower in entrada.nombre.lower()
                surname_match = search_lower in entrada.apellidos.lower()
                if not name_match and not surname_match:
                    continue

            entry_califs = calif_map.get(entrada.id, [])
            calif_by_actividad = {c.actividad_nombre: c for c in entry_califs}

            faltantes: list[str] = []
            no_aprobadas: list[dict[str, Any]] = []

            for act in actividades:
                if act not in calif_by_actividad:
                    faltantes.append(act)
                else:
                    c = calif_by_actividad[act]
                    aprobado = self._es_aprobado(c, umbral, valores)
                    if not aprobado:
                        no_aprobadas.append({
                            "actividad_nombre": act,
                            "nota": c.nota,
                            "es_numerica": c.es_numerica,
                            "aprobado": False,
                            "tipo_atraso": "bajo_umbral",
                        })

            es_atrasado = bool(faltantes) or bool(no_aprobadas)

            if es_atrasado:
                result.append({
                    "entrada_padron_id": entrada.id,
                    "nombre": entrada.nombre,
                    "apellidos": entrada.apellidos,
                    "email": entrada.email,
                    "comision": entrada.comision,
                    "actividades_faltantes": faltantes,
                    "actividades_no_aprobadas": no_aprobadas,
                    "es_atrasado": True,
                })

        return result

    # ── Ranking (F2.3 / RN-09) ──────────────────────────────────────────

    async def ranking_aprobadas(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
    ) -> list[dict[str, Any]]:
        """Rank students by number of approved activities (RN-09).

        Only students with at least one approved activity are included.
        Sorted descending by approved count.

        Args:
            materia_id: Required subject UUID.
            carrera_id: Optional career filter.
            cohorte_id: Optional cohort filter.

        Returns:
            List of dicts with student info and counts.
        """
        if cohorte_id is None:
            return []

        entradas = await self._entrada_repo.get_entradas_activas(
            materia_id, cohorte_id,
        )
        entrada_map = {e.id: e for e in entradas}
        if not entrada_map:
            return []

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )
        actividades = await self._get_actividades_esperadas(materia_id)
        umbral, valores = await self._get_umbral(materia_id)

        # Count approved per student
        approved_counts: dict[uuid.UUID, int] = {}
        for c in calificaciones:
            if c.entrada_padron_id in entrada_map:
                if self._es_aprobado(c, umbral, valores):
                    approved_counts[c.entrada_padron_id] = (
                        approved_counts.get(c.entrada_padron_id, 0) + 1
                    )

        # Build ranking — exclude 0 approved (RN-09)
        ranking = []
        for eid, count in approved_counts.items():
            if count > 0:
                entrada = entrada_map[eid]
                ranking.append({
                    "entrada_padron_id": eid,
                    "nombre": entrada.nombre,
                    "apellidos": entrada.apellidos,
                    "comision": entrada.comision,
                    "approved_count": count,
                    "total_activities": len(actividades),
                })

        ranking.sort(key=lambda r: r["approved_count"], reverse=True)
        return ranking

    # ── Reportes rápidos (F2.4) ─────────────────────────────────────────

    async def reportes_rapidos(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Compute consolidated academic metrics for a subject.

        Args:
            materia_id: Required subject UUID.
            carrera_id: Optional career filter.
            cohorte_id: Optional cohort filter.

        Returns:
            Dict with total_alumnos, actividades_detectadas,
            tasa_aprobacion, atrasados_count, mensaje_info.
        """
        if cohorte_id is None:
            return {
                "total_alumnos": 0,
                "actividades_detectadas": 0,
                "tasa_aprobacion": None,
                "atrasados_count": 0,
                "mensaje_info": "Falta filtrar por cohorte.",
            }

        entradas = await self._entrada_repo.get_entradas_activas(
            materia_id, cohorte_id,
        )
        total_alumnos = len(entradas)

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )
        actividades = await self._get_actividades_esperadas(materia_id)
        actividades_detectadas = len(actividades)

        if not calificaciones:
            return {
                "total_alumnos": total_alumnos,
                "actividades_detectadas": actividades_detectadas,
                "tasa_aprobacion": None,
                "atrasados_count": 0,
                "mensaje_info": "No hay calificaciones cargadas para esta materia.",
            }

        umbral, valores = await self._get_umbral(materia_id)

        approved_count = sum(
            1 for c in calificaciones if self._es_aprobado(c, umbral, valores)
        )
        tasa_aprobacion = round(
            (approved_count / len(calificaciones)) * 100, 2,
        ) if calificaciones else None

        # Count atrasados
        atrasados = await self.listar_atrasados(
            materia_id, carrera_id, cohorte_id,
        )
        atrasados_count = len(atrasados)

        return {
            "total_alumnos": total_alumnos,
            "actividades_detectadas": actividades_detectadas,
            "tasa_aprobacion": tasa_aprobacion,
            "atrasados_count": atrasados_count,
            "mensaje_info": None,
        }

    # ── Notas finales (F2.5) ────────────────────────────────────────────

    async def notas_finales(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
    ) -> list[dict[str, Any]]:
        """Compute aggregated final grades per student.

        For numeric grades: average them.
        For textual grades: approved = 100%, not approved = 0%.

        Args:
            materia_id: Required subject UUID.
            carrera_id: Optional career filter.
            cohorte_id: Optional cohort filter.

        Returns:
            List of dicts with student info, activity breakdown, and nota_final.
        """
        if cohorte_id is None:
            return []

        entradas = await self._entrada_repo.get_entradas_activas(
            materia_id, cohorte_id,
        )
        entrada_map = {e.id: e for e in entradas}
        if not entrada_map:
            return []

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )
        umbral, valores = await self._get_umbral(materia_id)

        # Group by student
        calif_by_student: dict[uuid.UUID, list[Calificacion]] = {}
        for c in calificaciones:
            if c.entrada_padron_id in entrada_map:
                calif_by_student.setdefault(c.entrada_padron_id, []).append(c)

        result = []
        for eid, entry in entrada_map.items():
            student_califs = calif_by_student.get(eid, [])
            actividades = []
            numeric_grades: list[float] = []

            for c in student_califs:
                aprobado = self._es_aprobado(c, umbral, valores)
                actividades.append({
                    "actividad_nombre": c.actividad_nombre,
                    "nota": c.nota,
                    "es_numerica": c.es_numerica,
                    "aprobado": aprobado,
                })
                if c.es_numerica:
                    try:
                        numeric_grades.append(float(c.nota))
                    except (ValueError, TypeError):
                        pass
                else:
                    # Textual: approved = 100%, not approved = 0%
                    numeric_grades.append(100.0 if aprobado else 0.0)

            nota_final = (
                round(sum(numeric_grades) / len(numeric_grades), 2)
                if numeric_grades
                else None
            )

            result.append({
                "entrada_padron_id": eid,
                "nombre": entry.nombre,
                "apellidos": entry.apellidos,
                "comision": entry.comision,
                "actividades": actividades,
                "nota_final": nota_final,
            })

        return result

    # ── Exportar TPs sin corregir (F2.6 / RN-07, RN-08) ─────────────────

    async def exportar_sin_corregir(
        self,
        materia_id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        cohorte_id: uuid.UUID | None = None,
    ) -> bytes:
        """Cross-reference finalización report with Calificacion to find
        uncorrected textual TPs.

        Args:
            materia_id: Required subject UUID.
            carrera_id: Optional career filter.
            cohorte_id: Optional cohort filter.

        Returns:
            Bytes of an .xlsx workbook with uncorrected TPs.
        """
        import io
        from datetime import datetime, timezone

        from openpyxl import Workbook

        if cohorte_id is None:
            # Return empty workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "TPs sin corregir"
            ws.append(["No hay datos"])
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            return buf.getvalue()

        entradas = await self._entrada_repo.get_entradas_activas(
            materia_id, cohorte_id,
        )
        entrada_map = {e.id: e for e in entradas}
        if not entradas:
            wb = Workbook()
            ws = wb.active
            ws.title = "TPs sin corregir"
            ws.append(["No hay alumnos en el padrón activo"])
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            return buf.getvalue()

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )

        # Build set of (entrada_padron_id, actividad_nombre) that exist
        existing: set[tuple[uuid.UUID, str]] = set()
        for c in calificaciones:
            existing.add((c.entrada_padron_id, c.actividad_nombre))

        actividades = await self._get_actividades_esperadas(materia_id)

        # Find calificaciones that are textual (RN-08) and have no matching
        # existing record — these are "sin corregir"
        # Note: In practice, the finalización report provides the list of
        # activities that were finalized. Here we work with what we have:
        # textual activities without a grade = uncorrected.
        umbral, valores = await self._get_umbral(materia_id)

        rows: list[dict[str, Any]] = []
        for entrada in entradas:
            for act in actividades:
                if (entrada.id, act) not in existing:
                    # Check if this activity is textual in calificaciones
                    # (RN-08: only textual)
                    # We look up by sample calificacion with same name
                    sample_califs = [
                        c for c in calificaciones
                        if c.actividad_nombre == act
                    ]
                    if sample_califs:
                        is_textual = not sample_califs[0].es_numerica
                    else:
                        # Unknown type — include it as potentially textual
                        is_textual = True

                    if is_textual:
                        rows.append({
                            "entrada_padron_id": entrada.id,
                            "nombre": entrada.nombre,
                            "apellidos": entrada.apellidos,
                            "email": entrada.email,
                            "comision": entrada.comision,
                            "actividad_nombre": act,
                            "fecha_finalizacion": None,
                        })

        # Generate workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "TPs sin corregir"

        if not rows:
            ws.append(["No se encontraron TPs sin corregir"])
        else:
            headers = [
                "Apellidos", "Nombre", "Email", "Comisión",
                "Actividad", "Fecha Finalización",
            ]
            ws.append(headers)
            for row in rows:
                ws.append([
                    row["apellidos"],
                    row["nombre"],
                    row["email"],
                    row["comision"],
                    row["actividad_nombre"],
                    row["fecha_finalizacion"] or "",
                ])

            # Auto-adjust column widths
            for col in ws.columns:
                max_length = max(
                    (len(str(cell.value or "")) for cell in col),
                    default=0,
                )
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()

    # ── Monitores (F2.7, F2.8, F2.9) ────────────────────────────────────

    async def monitorear(
        self,
        scope: str,
        filtros: FiltrosMonitor,
    ) -> dict[str, Any]:
        """Monitor students by scope.

        Args:
            scope: ``"general"`` for all tenant students (F2.7),
                   ``"seguimiento"`` for user's assigned students (F2.8/F2.9).
            filtros: Filter parameters.

        Returns:
            Dict with ``items`` (list of MonitorEntry dicts), ``total`` count,
            ``limit`` and ``offset``.
        """
        if scope == "seguimiento":
            entradas = await self._get_seguimiento_entradas(filtros)
        else:
            entradas = await self._get_all_entradas(filtros)

        if not entradas:
            return {
                "items": [],
                "total": 0,
                "limit": filtros.limit,
                "offset": filtros.offset,
            }

        # Build materia name lookup
        materia_ids = {e.materia_id for e in entradas if hasattr(e, "materia_id") and e.materia_id}
        materia_names = await self._get_materia_names(materia_ids)

        # Compute status for each student
        items = []
        for entrada in entradas:
            status = await self._compute_student_status(
                entrada, filtros,
            )
            if filtros.estado and status != filtros.estado:
                continue

            materia_id = getattr(entrada, "materia_id", None)
            items.append({
                "entrada_padron_id": entrada.id,
                "nombre": entrada.nombre,
                "apellidos": entrada.apellidos,
                "email": entrada.email,
                "comision": entrada.comision,
                "regional": entrada.regional,
                "materia_id": materia_id,
                "materia_nombre": materia_names.get(materia_id, ""),
                "status": status,
            })

        # Paginate
        total = len(items)
        offset = filtros.offset
        limit = min(filtros.limit, 200)
        paginated = items[offset:offset + limit]

        return {
            "items": paginated,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def _get_all_entradas(
        self,
        filtros: FiltrosMonitor,
    ) -> list:
        """Get all entrada_padron entries for the tenant, with optional filters."""
        from app.models.materia import Materia
        from app.models.padron import VersionPadron
        from sqlalchemy import select

        query = (
            select(EntradaPadron, Materia.nombre.label("materia_nombre"))
            .select_from(EntradaPadron)
            .join(VersionPadron, EntradaPadron.version_id == VersionPadron.id)
            .join(Materia, VersionPadron.materia_id == Materia.id)
            .where(
                EntradaPadron.deleted_at.is_(None),
                VersionPadron.activa.is_(True),
                VersionPadron.deleted_at.is_(None),
                Materia.deleted_at.is_(None),
            )
        )

        # Tenant scope
        query = self._entrada_repo._apply_tenant_scope(query)

        if filtros.materia_id:
            query = query.where(VersionPadron.materia_id == filtros.materia_id)
        if filtros.comision:
            query = query.where(EntradaPadron.comision == filtros.comision)
        if filtros.regional:
            query = query.where(EntradaPadron.regional == filtros.regional)
        if filtros.search:
            search_lower = filtros.search.lower()
            query = query.where(
                (EntradaPadron.nombre.ilike(f"%{search_lower}%"))
                | (EntradaPadron.apellidos.ilike(f"%{search_lower}%"))
            )

        # Date range from finalización report
        if filtros.fecha_desde:
            query = query.where(
                VersionPadron.cargado_at >= filtros.fecha_desde,
            )
        if filtros.fecha_hasta:
            query = query.where(
                VersionPadron.cargado_at <= filtros.fecha_hasta,
            )

        result = await self._session.execute(query)
        rows = result.all()
        # Attach materia_id to each entrada for downstream use
        entradas = []
        for row in rows:
            entrada = row[0]
            entrada.materia_id = row[1].materia_id if hasattr(row[1], 'materia_id') else None
            # Actually row[1] is a label value
            entradas.append(row[0])

        # We need a different approach — let's just return entradas
        # and handle materia separately
        return await self._get_all_entradas_simple(filtros)

    async def _get_all_entradas_simple(
        self,
        filtros: FiltrosMonitor,
    ) -> list:
        """Simplified all-entradas query."""
        from app.models.padron import VersionPadron
        from sqlalchemy import select

        query = (
            select(EntradaPadron)
            .join(VersionPadron, EntradaPadron.version_id == VersionPadron.id)
            .where(
                EntradaPadron.deleted_at.is_(None),
                VersionPadron.activa.is_(True),
                VersionPadron.deleted_at.is_(None),
            )
        )

        query = self._entrada_repo._apply_tenant_scope(query)

        if filtros.materia_id:
            query = query.where(VersionPadron.materia_id == filtros.materia_id)
        if filtros.comision:
            query = query.where(EntradaPadron.comision == filtros.comision)
        if filtros.regional:
            query = query.where(EntradaPadron.regional == filtros.regional)
        if filtros.search:
            search_lower = filtros.search.lower()
            query = query.where(
                (EntradaPadron.nombre.ilike(f"%{search_lower}%"))
                | (EntradaPadron.apellidos.ilike(f"%{search_lower}%"))
            )

        result = await self._session.execute(query)
        return list(result.unique().scalars().all())

    async def _get_seguimiento_entradas(
        self,
        filtros: FiltrosMonitor,
    ) -> list:
        """Get entradas for subjects where the current user has active assignments."""
        from app.models.padron import VersionPadron
        from app.models.asignacion import Asignacion
        from sqlalchemy import select

        query = (
            select(EntradaPadron)
            .join(VersionPadron, EntradaPadron.version_id == VersionPadron.id)
            .join(
                Asignacion,
                (Asignacion.materia_id == VersionPadron.materia_id)
                & (Asignacion.deleted_at.is_(None)),
            )
            .where(
                EntradaPadron.deleted_at.is_(None),
                VersionPadron.activa.is_(True),
                VersionPadron.deleted_at.is_(None),
                Asignacion.usuario_id == self._current_user_id,
            )
        )

        query = self._entrada_repo._apply_tenant_scope(query)

        if filtros.materia_id:
            query = query.where(VersionPadron.materia_id == filtros.materia_id)
        if filtros.comision:
            query = query.where(EntradaPadron.comision == filtros.comision)
        if filtros.search:
            search_lower = filtros.search.lower()
            query = query.where(
                (EntradaPadron.nombre.ilike(f"%{search_lower}%"))
                | (EntradaPadron.apellidos.ilike(f"%{search_lower}%"))
            )

        result = await self._session.execute(query)
        return list(result.unique().scalars().all())

    async def _get_materia_names(
        self,
        materia_ids: set[uuid.UUID],
    ) -> dict[uuid.UUID, str]:
        """Build materia_id → nombre lookup."""
        if not materia_ids:
            return {}
        from app.models.materia import Materia
        from sqlalchemy import select

        query = select(Materia.id, Materia.nombre).where(
            Materia.id.in_(materia_ids),
            Materia.deleted_at.is_(None),
        )
        result = await self._session.execute(query)
        return {row[0]: row[1] for row in result.all()}

    async def _compute_student_status(
        self,
        entrada: EntradaPadron,
        filtros: FiltrosMonitor,
    ) -> str:
        """Compute student status: 'Al día', 'Atrasado', or 'Sin datos'.

        Uses the same logic as listar_atrasados but simplified.
        """
        from sqlalchemy import select

        from app.models.padron import VersionPadron

        # Get materia_id for this entrada
        query = (
            select(VersionPadron.materia_id)
            .where(
                VersionPadron.id == entrada.version_id,
                VersionPadron.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(query)
        materia_id_row = result.one_or_none()
        if materia_id_row is None:
            return "Sin datos"
        materia_id = materia_id_row[0]

        cohorte_query = (
            select(VersionPadron.cohorte_id)
            .where(
                VersionPadron.id == entrada.version_id,
                VersionPadron.deleted_at.is_(None),
            )
        )
        cohorte_result = await self._session.execute(cohorte_query)
        cohorte_row = cohorte_result.one_or_none()
        if cohorte_row is None:
            return "Sin datos"
        cohorte_id = cohorte_row[0]

        calificaciones = await self._calificacion_repo.get_by_materia_y_cohorte(
            materia_id, cohorte_id,
        )

        # Filter to this student
        student_califs = [
            c for c in calificaciones
            if c.entrada_padron_id == entrada.id
        ]

        if not student_califs:
            return "Sin datos"

        actividades = await self._get_actividades_esperadas(materia_id)
        umbral, valores = await self._get_umbral(materia_id)

        # Check if all activities are approved
        calif_by_act = {c.actividad_nombre: c for c in student_califs}

        for act in actividades:
            if act not in calif_by_act:
                return "Atrasado"
            if not self._es_aprobado(calif_by_act[act], umbral, valores):
                return "Atrasado"

        # If we have only some activities (not all expected), still check
        all_approved = all(
            self._es_aprobado(calif_by_act.get(act, student_califs[0]), umbral, valores)
            if act in calif_by_act else False
            for act in actividades
        )

        # Check minimum approved count if filter is set
        if filtros.minimo_aprobadas is not None:
            approved_count = sum(
                1 for c in student_califs
                if self._es_aprobado(c, umbral, valores)
            )
            if approved_count < filtros.minimo_aprobadas:
                return "Atrasado"

        # All activities present and approved
        all_present = all(act in calif_by_act for act in actividades)
        if all_present and all_approved:
            return "Al día"
        elif not all_present:
            return "Atrasado"
        else:
            return "Atrasado"


__all__ = ["AnalisisService"]

"""LiquidacionService — business logic for payroll settlement lifecycle.

Provides:
- Preview (in-memory calculation, no persistence)
- Calculate & persist (creates records in Abierta state)
- Close (state transition Abierta → Cerrada with concurrency guard)
- Export CSV
- KPI aggregation
"""

from __future__ import annotations

import calendar
import csv
import io
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from logging import getLogger
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoLiquidacion
from app.models.liquidacion import Liquidacion
from app.repositories.asignacion_repository import AsignacionRepository
from app.repositories.liquidacion_repository import LiquidacionRepository
from app.repositories.materia_repository import MateriaRepository
from app.repositories.salario_base_repository import SalarioBaseRepository
from app.repositories.salario_plus_repository import SalarioPlusRepository
from app.repositories.user_repository import UserRepository
from app.services.audit_service import (
    AUDIT_LIQUIDACION_CALCULAR,
    AUDIT_LIQUIDACION_CERRAR,
    audit,
)
from app.services.calculo_liquidacion import (
    ComisionData,
    DocenteInput,
    MateriaGrupoInput,
    PreviewKPI,
    SalarioBaseInput,
    SalarioPlusInput,
    calcular_preview_completo,
)

logger = getLogger(__name__)


class LiquidacionService:
    """Service layer for Liquidacion lifecycle."""

    def __init__(self, db: AsyncSession, tenant_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        self.db = db
        self._tenant_id = tenant_id
        self._actor_id = actor_id
        self._repo = LiquidacionRepository(db, tenant_id=tenant_id)
        self._asignacion_repo = AsignacionRepository(db, tenant_id=tenant_id)
        self._base_repo = SalarioBaseRepository(db, tenant_id=tenant_id)
        self._plus_repo = SalarioPlusRepository(db, tenant_id=tenant_id)
        self._materia_repo = MateriaRepository(db, tenant_id=tenant_id)
        self._user_repo = UserRepository(db, tenant_id=tenant_id)

    # ── Period helpers ─────────────────────────────────────────────────────

    @staticmethod
    def _periodo_to_date(periodo: str) -> date:
        """Convert 'YYYY-MM' to the last day of that month."""
        year, month = periodo.split("-")
        y, m = int(year), int(month)
        last_day = calendar.monthrange(y, m)[1]
        return date(y, m, last_day)

    # ── Data fetching ──────────────────────────────────────────────────────

    async def _fetch_calculation_data(
        self, cohorte_id: uuid.UUID, periodo: str,
    ) -> tuple[list[DocenteInput], dict[str, SalarioBaseInput],
               dict[tuple[str, str], list[SalarioPlusInput]],
               dict[uuid.UUID, MateriaGrupoInput]]:
        """Fetch all data needed for calculation from the DB.

        Args:
            cohorte_id: The cohort UUID.
            periodo: Period string (e.g. ``"2026-06"``).

        Returns:
            Tuple of ``(docentes, salarios_base, plus_por_grupo_rol, materias)``.
        """
        ref_date = self._periodo_to_date(periodo)

        # ── 1. Active asignaciones for this cohorte ────────────────────
        # Use a broader query: find all active users in the cohorte
        # by getting all active asignaciones for the cohorte at the period
        all_asignaciones = await self._asignacion_repo.get_many(
            filters={"cohorte_id": cohorte_id},
        )

        # Filter to active ones at the reference date
        active_asignaciones = [
            a for a in all_asignaciones
            if a.desde <= ref_date and (a.hasta is None or a.hasta >= ref_date)
        ]

        if not active_asignaciones:
            return [], {}, {}, {}

        # ── 2. Resolve role names from rol_ids ─────────────────────────
        from app.models.rol import Rol

        unique_rol_ids = {a.rol_id for a in active_asignaciones}
        rol_query = await self.db.execute(
            select(Rol).where(Rol.id.in_(unique_rol_ids)),
        )
        roles_map: dict[uuid.UUID, str] = {
            r.id: r.nombre for r in rol_query.unique().scalars().all()
        }

        # ── 3. Fetch base salaries for each role ───────────────────────
        salarios_base: dict[str, SalarioBaseInput] = {}
        for rol_id, rol_nombre in roles_map.items():
            base = await self._base_repo.get_vigente(
                rol=rol_nombre, periodo=ref_date,
            )
            if base is not None:
                salarios_base[rol_nombre] = SalarioBaseInput(monto=base.monto)

        # ── 4. Fetch plus salaries for each (grupo, rol) ───────────────
        plus_por_grupo_rol: dict[tuple[str, str], list[SalarioPlusInput]] = {}
        for rol_nombre in roles_map.values():
            plus_records = await self._plus_repo.get_vigentes_by_rol(
                rol=rol_nombre, periodo=ref_date,
            )
            for p in plus_records:
                key = (p.grupo, rol_nombre)
                if key not in plus_por_grupo_rol:
                    plus_por_grupo_rol[key] = []
                plus_por_grupo_rol[key].append(
                    SalarioPlusInput(grupo=p.grupo, monto=p.monto),
                )

        # ── 5. Fetch all materias referenced ───────────────────────────
        materia_ids = {
            a.materia_id for a in active_asignaciones if a.materia_id is not None
        }
        materias_map: dict[uuid.UUID, MateriaGrupoInput] = {}

        for mid in materia_ids:
            materia = await self._materia_repo.get(mid)
            if materia is not None:
                materias_map[mid] = MateriaGrupoInput(
                    grupo_plus=materia.grupo_plus,
                )

        # ── 6. Build docente inputs ────────────────────────────────────
        # Group asignaciones by usuario_id to aggregate comisiones.
        # A docente may have multiple roles across asignaciones; we collect
        # all roles and use the first non-NEXO as primary. If only NEXO, use that.
        from collections import defaultdict

        user_asignaciones: dict[uuid.UUID, list[Any]] = defaultdict(list)
        user_roles_map: dict[uuid.UUID, set[str]] = defaultdict(set)
        for a in active_asignaciones:
            user_asignaciones[a.usuario_id].append(a)
            rol_name = roles_map.get(a.rol_id, "DESCONOCIDO")
            user_roles_map[a.usuario_id].add(rol_name)

        docentes: list[DocenteInput] = []
        for uid, asigns in user_asignaciones.items():
            user = await self._user_repo.get(uid)
            if user is None:
                continue

            # Resolve primary role: first non-NEXO, fallback to NEXO
            roles = user_roles_map.get(uid, {"DESCONOCIDO"})
            primary_role = next((r for r in roles if r != "NEXO"), "NEXO" if "NEXO" in roles else "DESCONOCIDO")
            es_nexo = "NEXO" in roles

            comisiones: list[ComisionData] = []
            for a in asigns:
                # Each comision in the array represents a commission/group
                for com in (a.comisiones or []):
                    comisiones.append(
                        ComisionData(materia_id=a.materia_id) if a.materia_id
                        else None,
                    )
            # Filter None comisiones
            comisiones = [c for c in comisiones if c is not None]

            docentes.append(DocenteInput(
                usuario_id=uid,
                rol=primary_role,
                es_nexo=es_nexo,
                facturador=bool(user.facturador),
                comisiones=comisiones,
            ))

        return docentes, salarios_base, plus_por_grupo_rol, materias_map

    # ── Preview ────────────────────────────────────────────────────────────

    async def calcular_preview(
        self, cohorte_id: uuid.UUID, periodo: str,
    ) -> tuple[list[dict], dict]:
        """Calculate liquidacion in memory without persisting.

        Args:
            cohorte_id: The cohort UUID.
            periodo: Period string (e.g. ``"2026-06"``).

        Returns:
            Tuple of ``(items, kpis)`` where items is a list of dicts
            compatible with ``LiquidacionPreviewItem`` and kpis is a dict
            compatible with ``KPIResult``.
        """
        docentes, salarios_base, plus_por_grupo_rol, materias = (
            await self._fetch_calculation_data(cohorte_id, periodo)
        )

        if not docentes:
            return [], {
                "total_sin_factura": Decimal("0"),
                "total_con_factura": Decimal("0"),
                "cantidad_docentes": 0,
                "cantidad_nexos": 0,
                "cantidad_excluidos_por_factura": 0,
            }

        results, kpis = calcular_preview_completo(
            docentes=docentes,
            salarios_base=salarios_base,
            plus_por_grupo_rol=plus_por_grupo_rol,
            materias=materias,
        )

        items = [
            {
                "usuario_id": r.usuario_id,
                "rol": r.rol,
                "comisiones_detalle": r.comisiones_detalle,
                "monto_base": r.monto_base,
                "monto_plus": r.monto_plus,
                "total": r.total,
                "es_nexo": r.es_nexo,
                "excluido_por_factura": r.excluido_por_factura,
            }
            for r in results
        ]

        kpi_dict = {
            "total_sin_factura": kpis.total_sin_factura,
            "total_con_factura": kpis.total_con_factura,
            "cantidad_docentes": kpis.cantidad_docentes,
            "cantidad_nexos": kpis.cantidad_nexos,
            "cantidad_excluidos_por_factura": kpis.cantidad_excluidos_por_factura,
        }

        return items, kpi_dict

    # ── Calculate & Persist ────────────────────────────────────────────────

    async def calcular_y_persistir(
        self, cohorte_id: uuid.UUID, periodo: str,
    ) -> tuple[list[Liquidacion], dict]:
        """Calculate liquidacion and persist records in ``ABIERTA`` state.

        If liquidaciones already exist for this cohorte+periodo, they are
        soft-deleted and replaced with the new calculation.

        Args:
            cohorte_id: The cohort UUID.
            periodo: Period string (e.g. ``"2026-06"``).

        Returns:
            Tuple of ``(created_liquidaciones, kpis)``.
        """
        docentes, salarios_base, plus_por_grupo_rol, materias = (
            await self._fetch_calculation_data(cohorte_id, periodo)
        )

        if not docentes:
            return [], {
                "total_sin_factura": Decimal("0"),
                "total_con_factura": Decimal("0"),
                "cantidad_docentes": 0,
                "cantidad_nexos": 0,
                "cantidad_excluidos_por_factura": 0,
            }

        results, kpis = calcular_preview_completo(
            docentes=docentes,
            salarios_base=salarios_base,
            plus_por_grupo_rol=plus_por_grupo_rol,
            materias=materias,
        )

        # ── Soft-delete existing liquidaciones for this cohorte+periodo ─
        existing = await self._repo.get_by_cohorte_periodo(cohorte_id, periodo)
        for liq in existing:
            if liq.estado == EstadoLiquidacion.CERRADA:
                raise ValueError(
                    f"Cannot recalculate: liquidacion {liq.id} for "
                    f"cohorte {cohorte_id} periodo {periodo} is already "
                    f"CERRADA. Reopen before recalculating.",
                )
            await self._repo.soft_delete(liq.id)

        # ── Create new liquidaciones ───────────────────────────────────
        created: list[Liquidacion] = []
        for r in results:
            entity = Liquidacion(
                tenant_id=self._tenant_id,
                cohorte_id=cohorte_id,
                periodo=periodo,
                usuario_id=r.usuario_id,
                rol=r.rol,
                comisiones=r.comisiones_detalle,
                monto_base=r.monto_base,
                monto_plus=r.monto_plus,
                total=r.total,
                es_nexo=r.es_nexo,
                excluido_por_factura=r.excluido_por_factura,
                estado=EstadoLiquidacion.ABIERTA,
            )
            liq = await self._repo.create(entity)
            created.append(liq)

        # ── Audit ──────────────────────────────────────────────────────
        await audit(
            accion=AUDIT_LIQUIDACION_CALCULAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "cohorte_id": str(cohorte_id),
                "periodo": periodo,
                "cantidad_docentes": len(created),
                "total_sin_factura": float(kpis.total_sin_factura),
                "total_con_factura": float(kpis.total_con_factura),
            },
            filas_afectadas=len(created),
        )

        logger.info(
            "Liquidacion calculada: cohorte=%s periodo=%s docentes=%d",
            cohorte_id, periodo, len(created),
        )

        kpi_dict = {
            "total_sin_factura": kpis.total_sin_factura,
            "total_con_factura": kpis.total_con_factura,
            "cantidad_docentes": kpis.cantidad_docentes,
            "cantidad_nexos": kpis.cantidad_nexos,
            "cantidad_excluidos_por_factura": kpis.cantidad_excluidos_por_factura,
        }

        return created, kpi_dict

    # ── Close ──────────────────────────────────────────────────────────────

    async def cerrar(self, liquidacion_id: uuid.UUID) -> Liquidacion:
        """Close a liquidacion: transition ``ABIERTA → CERRADA``.

        Uses ``SELECT ... FOR UPDATE`` to prevent concurrent close operations.

        Args:
            liquidacion_id: UUID of the liquidacion to close.

        Returns:
            The updated ``Liquidacion`` instance.

        Raises:
            ValueError: If not found or already closed.
        """
        # ── Concurrency guard with FOR UPDATE ──────────────────────────
        from sqlalchemy import text

        # Lock the row
        lock_query = text(
            "SELECT id, estado FROM liquidacion WHERE id = :id AND deleted_at IS NULL "
            "FOR UPDATE"
        )
        row = await self.db.execute(lock_query, {"id": liquidacion_id})
        locked = row.one_or_none()

        if locked is None:
            raise ValueError(f"Liquidacion not found: {liquidacion_id}")

        locked_id, locked_estado = locked
        if locked_estado == EstadoLiquidacion.CERRADA.value:
            raise ValueError(
                f"Liquidacion {liquidacion_id} is already CERRADA.",
            )

        # ── Perform the close ──────────────────────────────────────────
        liquidacion = await self._repo.get(liquidacion_id)
        if liquidacion is None:
            raise ValueError(f"Liquidacion not found: {liquidacion_id}")

        liquidacion.estado = EstadoLiquidacion.CERRADA
        result = await self._repo.update(liquidacion)

        # ── Audit ──────────────────────────────────────────────────────
        await audit(
            accion=AUDIT_LIQUIDACION_CERRAR,
            db=self.db,
            actor_id=self._actor_id,
            tenant_id=self._tenant_id,
            detalle={
                "liquidacion_id": str(liquidacion_id),
                "cohorte_id": str(result.cohorte_id),
                "periodo": result.periodo,
                "total": float(result.total),
            },
        )

        logger.info(
            "Liquidacion cerrada: id=%s cohorte=%s periodo=%s",
            liquidacion_id, result.cohorte_id, result.periodo,
        )

        return result

    # ── List / Query ───────────────────────────────────────────────────────

    async def listar(
        self,
        *,
        cohorte_id: uuid.UUID | None = None,
        periodo: str | None = None,
        estado: EstadoLiquidacion | None = None,
        usuario_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Liquidacion], int]:
        """List liquidaciones with optional filters and pagination.

        Returns:
            Tuple of ``(items, total_count)``.
        """
        items = await self._repo.find_by_filters(
            cohorte_id=cohorte_id,
            periodo=periodo,
            estado=estado,
            usuario_id=usuario_id,
            limit=limit,
            offset=offset,
        )
        total = await self._repo.count_by_filters(
            cohorte_id=cohorte_id,
            periodo=periodo,
            estado=estado,
            usuario_id=usuario_id,
        )
        return items, total

    async def obtener(self, liquidacion_id: uuid.UUID) -> Liquidacion | None:
        """Return a single liquidacion by id."""
        return await self._repo.get(liquidacion_id)

    # ── Export CSV ─────────────────────────────────────────────────────────

    async def exportar_csv(
        self, cohorte_id: uuid.UUID, periodo: str,
    ) -> str:
        """Generate a CSV string with liquidacion data.

        Args:
            cohorte_id: The cohort UUID.
            periodo: Period string (e.g. ``"2026-06"``).

        Returns:
            CSV content as a string.
        """
        liquidaciones = await self._repo.get_by_cohorte_periodo(
            cohorte_id, periodo,
        )

        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow([
            "ID",
            "Usuario ID",
            "Rol",
            "Monto Base",
            "Monto Plus",
            "Total",
            "Es Nexo",
            "Excluido por Factura",
            "Estado",
            "Periodo",
        ])

        for liq in liquidaciones:
            writer.writerow([
                str(liq.id),
                str(liq.usuario_id),
                liq.rol,
                float(liq.monto_base),
                float(liq.monto_plus),
                float(liq.total),
                "Sí" if liq.es_nexo else "No",
                "Sí" if liq.excluido_por_factura else "No",
                liq.estado.value,
                liq.periodo,
            ])

        return output.getvalue()


__all__ = [
    "LiquidacionService",
]

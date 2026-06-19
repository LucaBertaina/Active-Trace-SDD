"""Seed de liquidaciones — puebla la tabla liquidacion con datos multi-período.

Genera liquidaciones para las cohortes existentes en varios períodos (meses)
con docentes en roles relevantes (PROFESOR, TUTOR, COORDINADOR, NEXO),
mezclando estados ABIERTA y CERRADA.

Uso:
    python seed_liquidaciones.py

Requiere que la base esté migrada y tenga datos (tenant, cohortes, usuarios,
asignaciones, salario_base, salario_plus).
"""

from __future__ import annotations

import asyncio
import random
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import select, text

from app.core.database import AsyncSessionLocal
from app.models.enums import EstadoLiquidacion
from app.models.liquidacion import Liquidacion

# ── Datos de ejemplo para generar liquidaciones realistas ──────────────

ROLES_MAP = {
    "PROFESOR": (450000.00, "Docente titular"),
    "TUTOR": (280000.00, "Auxiliar docente"),
    "COORDINADOR": (550000.00, "Coordinador"),
    "NEXO": (320000.00, "Enlace académico"),
}

PLUS_POR_MATERIA: dict[str, dict[str, float]] = {
    "Programación I": {"grupo": "PROG", "monto": 50000.00},
    "Programación II": {"grupo": "PROG", "monto": 50000.00},
    "Base de Datos I": {"grupo": "BD", "monto": 45000.00},
    "Base de Datos II": {"grupo": "BD", "monto": 45000.00},
    "Laboratorio de Software I": {"grupo": "LAB", "monto": 40000.00},
    "Laboratorio de Software II": {"grupo": "LAB", "monto": 40000.00},
    "Matemática I": {"grupo": None, "monto": 0.00},
    "Matemática II": {"grupo": None, "monto": 0.00},
}

PERIODOS = [
    "2025-03", "2025-04", "2025-05", "2025-06",
    "2025-08", "2025-09", "2025-10", "2025-11",
    "2026-03", "2026-04", "2026-05", "2026-06",
]


async def get_tenant_id(session) -> uuid.UUID | None:
    result = await session.execute(select(text("id FROM tenant LIMIT 1")))
    row = result.mappings().first()
    return row["id"] if row else None


async def get_cohortes(session) -> list[dict]:
    result = await session.execute(
        select(text("id, nombre FROM cohorte WHERE deleted_at IS NULL"))
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]


async def get_docentes_con_roles(session) -> list[dict]:
    """Obtiene usuarios con asignaciones activas en roles docentes."""
    result = await session.execute(text("""
        SELECT DISTINCT u.id, u.nombre, u.apellidos, u.facturador, r.nombre as rol
        FROM "user" u
        JOIN asignacion a ON a.usuario_id = u.id
        JOIN rol r ON r.id = a.rol_id
        WHERE u.deleted_at IS NULL
          AND a.deleted_at IS NULL
          AND r.nombre IN ('PROFESOR', 'TUTOR', 'COORDINADOR', 'NEXO')
        ORDER BY u.nombre
    """))
    return [dict(r) for r in result.mappings().all()]


async def get_materias(session) -> list[dict]:
    """Obtiene todas las materias activas con su grupo_plus."""
    result = await session.execute(text("""
        SELECT id, nombre, codigo, grupo_plus
        FROM materia
        WHERE deleted_at IS NULL
        ORDER BY nombre
    """))
    return [dict(r) for r in result.mappings().all()]


def calcular_liquidacion(
    docente: dict,
    materias: list[dict],
    periodo: str,
) -> dict:
    """Calcula monto_base, monto_plus y total para un docente."""
    rol = docente["rol"]
    base_info = ROLES_MAP.get(rol, (0, ""))
    monto_base = base_info[0]

    es_nexo = rol == "NEXO"
    excluido_por_factura = bool(docente["facturador"])

    # Calcular plus según materias asignadas
    comisiones = []
    monto_plus = 0.0
    for mat in materias:
        info = PLUS_POR_MATERIA.get(mat["nombre"], {"grupo": None, "monto": 0.0})
        if info["grupo"] and info["monto"] > 0:
            # Verificar si existe salario_plus para este grupo+rol
            plus_monto = info["monto"]
            if rol == "TUTOR":
                plus_monto = plus_monto / 2  # Tutores cobran mitad de plus
        else:
            plus_monto = 0.0

        comision = {
            "materia_id": str(mat["id"]),
            "materia_nombre": mat["nombre"],
            "grupo": info["grupo"],
            "monto": plus_monto,
        }
        comisiones.append(comision)
        monto_plus += plus_monto

    total = monto_base + monto_plus
    if excluido_por_factura:
        total = 0.0

    return {
        "usuario_id": docente["id"],
        "rol": rol,
        "comisiones": comisiones,
        "monto_base": round(monto_base, 2),
        "monto_plus": round(monto_plus, 2),
        "total": round(total, 2),
        "es_nexo": es_nexo,
        "excluido_por_factura": excluido_por_factura,
    }


async def seed_liquidaciones() -> None:
    async with AsyncSessionLocal() as session:
        print(">> Sembrando liquidaciones...")

        tenant_id = await get_tenant_id(session)
        if not tenant_id:
            print("[ERROR] No hay tenants")
            return
        print(f"  Tenant: {tenant_id}")

        cohortes = await get_cohortes(session)
        print(f"  Cohortes: {len(cohortes)} -> {[c['nombre'] for c in cohortes]}")

        docentes = await get_docentes_con_roles(session)
        print(f"  Docentes con roles liquidables: {len(docentes)}")
        for d in docentes:
            print(f"    - {d['nombre']} {d.get('apellidos','')} ({d['rol']}) facturador={d['facturador']}")

        if not docentes:
            print("[ERROR] No hay docentes con asignaciones activas")
            return

        total_creadas = 0

        for cohorte in cohortes:
            # Usamos todas las materias activas (la tabla comision no existe aún)
            materias = await get_materias(session)
            print(f"\n  --- Cohorte: {cohorte['nombre']} ({len(materias)} materias) ---")

            # Elegir periodos que correspondan a esta cohorte
            cohorte_nombre = cohorte["nombre"]
            if "2025" in cohorte_nombre:
                periodos_cohorte = [p for p in PERIODOS if "2025" in p]
            elif "MAR-2026" in cohorte_nombre:
                periodos_cohorte = [p for p in PERIODOS if "2026" in p]
            elif "C4" in cohorte_nombre:
                periodos_cohorte = ["2026-08", "2026-09", "2026-10"]
            else:
                periodos_cohorte = PERIODOS[-4:]  # últimos 4

            for periodo in periodos_cohorte:
                batch = []
                for docente in docentes:
                    liq_data = calcular_liquidacion(docente, materias, periodo)

                    # Determinar estado: periodos anteriores cerrados, último/s abiertos
                    if periodo in PERIODOS[-3:]:
                        estado = EstadoLiquidacion.ABIERTA
                    else:
                        estado = EstadoLiquidacion.CERRADA

                    # Fecha de creación simulada (día 15 del mes de liquidación)
                    y, m = periodo.split("-")
                    dia = min(15, 28)
                    created_at = datetime(
                        int(y), int(m), dia,
                        random.randint(8, 18), random.randint(0, 59),
                        tzinfo=timezone.utc,
                    )

                    entry = Liquidacion(
                        tenant_id=tenant_id,
                        cohorte_id=cohorte["id"],
                        periodo=periodo,
                        usuario_id=docente["id"],
                        rol=liq_data["rol"],
                        comisiones=liq_data["comisiones"],
                        monto_base=liq_data["monto_base"],
                        monto_plus=liq_data["monto_plus"],
                        total=liq_data["total"],
                        es_nexo=liq_data["es_nexo"],
                        excluido_por_factura=liq_data["excluido_por_factura"],
                        estado=estado,
                        created_at=created_at,
                    )
                    batch.append(entry)
                    total_creadas += 1

                session.add_all(batch)
                await session.flush()
                print(f"    Periodo {periodo}: {len(batch)} liquidaciones ({estado.value})")

        await session.commit()
        print(f"\n[OK] Seed completado: {total_creadas} liquidaciones en total.")


async def main() -> None:
    await seed_liquidaciones()


if __name__ == "__main__":
    asyncio.run(main())

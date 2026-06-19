"""Seed de auditoria - puebla la tabla audit_log con datos ficticios.

Genera ~500 registros distribuidos en los ultimos 30 dias para que los
dashboards de auditoria tengan datos que mostrar.

Uso:
    python seed_audit_log.py

Requiere que la base este migrada y tenga datos (tenant, users, materias).
"""

from __future__ import annotations

import argparse
import asyncio
import random
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text

from app.core.database import AsyncSessionLocal
from app.models.audit_log import AuditLog

# Acciones disponibles (con su peso para distribucion realista)
ACCIONES_POR_PESO: list[tuple[str, int]] = [
    ("CALIFICACIONES_IMPORTAR", 3),
    ("PADRON_CARGAR", 2),
    ("ANALISIS_CONSULTAR", 3),
    ("COMUNICACION_ENVIAR", 5),
    ("COMUNICACION_APROBAR", 3),
    ("COMUNICACION_RECHAZAR", 2),
    ("ENCUENTRO_SLOT_CREAR", 2),
    ("ENCUENTRO_INSTANCIA_MODIFICAR", 3),
    ("ENCUENTRO_EXPORTAR_HTML", 1),
    ("COLOQUIO_CONVOCATORIA_CREAR", 2),
    ("COLOQUIO_RESERVA_CREAR", 3),
    ("COLOQUIO_RESERVA_CANCELAR", 1),
    ("COLOQUIO_RESULTADO_REGISTRAR", 2),
    ("ASIGNACION_MODIFICAR", 3),
    ("AVISO_PUBLICAR", 2),
    ("AVISO_CONFIRMAR", 3),
    ("TAREA_CREAR", 2),
    ("TAREA_ACTUALIZAR_ESTADO", 3),
    ("TAREA_COMENTAR", 2),
    ("PERFIL_MODIFICAR", 3),
    ("MENSAJE_ENVIAR", 4),
    ("GUARDIA_CREAR", 2),
    ("LIQUIDACION_CALCULAR", 1),
    ("LIQUIDACION_CERRAR", 1),
    ("FACTURA_CAMBIAR_ESTADO", 1),
    ("IMPERSONACION_INICIAR", 1),
    ("IMPERSONACION_FINALIZAR", 1),
]

ACCIONES = [a for a, w in ACCIONES_POR_PESO for _ in range(w)]

IPS = ["190.210.32.{}", "181.164.100.{}", "201.235.50.{}", "172.16.0.{}", "10.0.1.{}"]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def _gen_ip() -> str:
    return random.choice(IPS).format(random.randint(1, 254))


def _gen_detalle(accion: str) -> dict | None:
    """Genera un detalle JSONB realista segun la accion."""
    detalles: dict[str, list[dict]] = {
        "CALIFICACIONES_IMPORTAR": [
            {"archivo": "notas_parcial1.xlsx", "filas": 42},
            {"archivo": "actas_finales.csv", "filas": 28},
            {"archivo": "recuperatorio.xlsx", "filas": 15},
        ],
        "PADRON_CARGAR": [
            {"archivo": "padron_2026.csv", "versiones": 2},
            {"archivo": "actualizacion_alumnos.xlsx", "nuevos": 12},
        ],
        "COMUNICACION_ENVIAR": [
            {"tipo": "email", "destinatarios": 35, "template": "recordatorio_parcial"},
            {"tipo": "email", "destinatarios": 120, "template": "cierre_actas"},
        ],
        "AVISO_PUBLICAR": [
            {"titulo": "Inicio de clases 2026", "alcance": "global"},
            {"titulo": "Cierre de actas parciales", "alcance": "global"},
            {"titulo": "Recordatorio TP1 Programacion I", "alcance": "por_materia"},
        ],
        "COLOQUIO_CONVOCATORIA_CREAR": [
            {"instancia": "Coloquio Final", "cupos": 5},
        ],
        "COLOQUIO_RESULTADO_REGISTRAR": [
            {"resultado": "APROBADO", "nota": random.choice([6, 7, 8, 9, 10])},
            {"resultado": "DESAPROBADO", "nota": random.choice([2, 3, 4])},
        ],
    }
    opts = detalles.get(accion)
    return random.choice(opts) if opts else None


async def seed_audit_log(total_entries: int = 500) -> None:
    """Inserta registros de auditoria ficticios en la base existente."""
    async with AsyncSessionLocal() as session:
        print(">> Leyendo datos existentes...")

        # Obtener tenant
        result = await session.execute(select(AuditLog).limit(1))
        _ = result  # just check connection

        result = await session.execute(
            select(text("id, slug FROM tenant LIMIT 1"))
        )
        tenant_row = result.mappings().first()
        if not tenant_row:
            print("[ERROR] No hay tenants en la base. Ejecuta primero seed_dev.py")
            return
        tenant_id = tenant_row["id"]
        print(f"  Tenant: {tenant_row['slug']}")

        # Obtener usuarios
        result = await session.execute(
            select(text("id, nombre FROM \"user\" ORDER BY random()"))
        )
        users = list(result.mappings().all())
        if not users:
            print("[ERROR] No hay usuarios en la base.")
            return
        print(f"  Usuarios: {len(users)}")

        # Obtener materias
        result = await session.execute(
            select(text("id, codigo, nombre FROM materia ORDER BY random()"))
        )
        materias = list(result.mappings().all())
        print(f"  Materias: {len(materias)}")

        # Generar entradas
        print(f"\n>> Generando {total_entries} registros...")
        now = datetime.now(timezone.utc)
        batch = []

        for i in range(total_entries):
            days_ago = min(random.expovariate(1 / 7), 30)
            fecha = now - timedelta(
                days=days_ago,
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
            )
            accion = random.choice(ACCIONES)
            actor = random.choice(users)
            materia = random.choice(materias) if random.random() < 0.6 else None
            filas = random.randint(0, 100) if accion in (
                "CALIFICACIONES_IMPORTAR", "PADRON_CARGAR"
            ) else 0
            detalle = _gen_detalle(accion)

            entry = AuditLog(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                fecha_hora=fecha,
                actor_id=actor["id"],
                impersonado_id=None,
                materia_id=materia["id"] if materia else None,
                accion=accion,
                detalle=detalle,
                filas_afectadas=filas,
                ip=_gen_ip(),
                user_agent=UA,
            )
            batch.append(entry)

            if len(batch) >= 50:
                session.add_all(batch)
                await session.flush()
                print(f"  + {len(batch)} registros ({(i + 1)}/{total_entries})")
                batch = []

        if batch:
            session.add_all(batch)
            await session.flush()
            print(f"  + {len(batch)} registros ({total_entries}/{total_entries})")

        await session.commit()
        print(f"\n[OK] Seed completado: {total_entries} registros en audit_log.")


async def seed_comunicaciones(por_materia: int = 10) -> None:
    """Inserta comunicaciones ficticias via SQL raw.

    Usa INSERT directo porque el enum Python (``PENDIENTE``) no coincide
    con el enum de la DB (``Pendiente``) — bug dormido del modelo.
    """
    async with AsyncSessionLocal() as session:
        print(">> Sembrando comunicaciones...")

        result = await session.execute(
            select(text("id, slug FROM tenant LIMIT 1"))
        )
        tenant_row = result.mappings().first()
        if not tenant_row:
            print("[ERROR] No hay tenants")
            return
        tenant_id = tenant_row["id"]

        result = await session.execute(
            select(text("id, nombre, apellidos FROM \"user\" ORDER BY random()"))
        )
        users = list(result.mappings().all())
        if not users:
            print("[ERROR] No hay usuarios")
            return

        result = await session.execute(
            select(text("id, codigo, nombre FROM materia ORDER BY random()"))
        )
        materias = list(result.mappings().all())
        if not materias:
            print("[ERROR] No hay materias")
            return

        now = datetime.now(timezone.utc)
        ESTADOS_DB = ["Pendiente", "Enviado", "Error"]
        pesos = [3, 6, 1]
        total = 0
        ASUNTOS = [
            "Recordatorio de parcial", "Resultados de examen",
            "Informacion importante", "Aviso de clase",
            "Notificacion de acta",
        ]
        # Usamos connection.execute() raw (bypassea el ORM y su Enum)
        raw_conn = await session.connection()
        for materia in materias:
            docentes = random.sample(users, min(random.randint(1, 3), len(users)))
            for docente in docentes:
                cant = random.randint(3, por_materia)
                for _ in range(cant):
                    estado = random.choices(ESTADOS_DB, weights=pesos, k=1)[0]
                    days_ago = random.randint(0, 30)
                    await raw_conn.execute(
                        text("""
                            INSERT INTO comunicacion
                                (id, tenant_id, enviado_por, lote_id, materia_id,
                                 destinatario, asunto, cuerpo, estado, created_at)
                            VALUES
                                (:id, :tenant_id, :enviado_por, :lote_id, :materia_id,
                                 :destinatario, :asunto, :cuerpo, :estado, :created_at)
                        """),
                        {
                            "id": uuid.uuid4(),
                            "tenant_id": tenant_id,
                            "enviado_por": docente["id"],
                            "lote_id": uuid.uuid4(),
                            "materia_id": materia["id"],
                            "destinatario": f"alumno_{random.randint(1, 999)}@test.com",
                            "asunto": random.choice(ASUNTOS),
                            "cuerpo": "Cuerpo del mensaje de prueba",
                            "estado": estado,
                            "created_at": now - timedelta(days=days_ago),
                        },
                    )
                    total += 1

        await session.commit()
        print(f"\n[OK] Seed completado: {total} comunicaciones en {len(materias)} materias.")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Seed datos para dashboard de auditoria")
    parser.add_argument("--count", type=int, default=500, help="Cantidad de registros audit_log (default: 500)")
    args = parser.parse_args()
    await seed_audit_log(args.count)
    await seed_comunicaciones()


if __name__ == "__main__":
    asyncio.run(main())

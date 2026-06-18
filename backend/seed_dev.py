"""Seed de desarrollo completo — puebla toda la base con datos simulados.

Genera un escenario realista tipo UTN FRA con todas las entidades del
sistema para poder verificar visualmente que todo funciona.

Uso:
    python seed_dev.py                    # seed completo
    python seed_dev.py --quick            # solo base (tenant, admin, roles, permisos)
    python seed_dev.py --alumnos 30       # cambiar cantidad de alumnos

Requiere que la base esté migrada (``alembic upgrade head``) y que
``.env`` tenga credenciales válidas.
"""

from __future__ import annotations

import argparse
import asyncio
import random
import uuid
from collections.abc import Sequence
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import encrypt_value, hash_email, hash_password
from app.models.asignacion import Asignacion
from app.models.aviso import Aviso, AcknowledgmentAviso
from app.models.calificacion import Calificacion, OrigenCalificacion
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.comunicacion import Comunicacion
from app.models.enums import (
    AlcanceAviso,
    DiaSemana,
    EstadoComunicacion,
    EstadoEncuentro,
    EstadoEntidad,
    EstadoGuardia,
    EstadoLiquidacion,
    EstadoReserva,
    EstadoTarea,
    EstadoUsuario,
    SeveridadAviso,
    TipoEvaluacion,
)
from app.models.evaluacion import Evaluacion
from app.models.factura import Factura
from app.models.fecha_academica import FechaAcademica
from app.models.guardia import Guardia
from app.models.hilo_mensaje import HiloMensaje
from app.models.instancia_encuentro import InstanciaEncuentro
from app.models.liquidacion import Liquidacion
from app.models.materia import Materia
from app.models.mensaje import Mensaje
from app.models.padron import EntradaPadron, VersionPadron
from app.models.padron_coloquio import PadronColoquio
from app.models.permiso import Permiso
from app.models.programa_materia import ProgramaMateria
from app.models.reserva_evaluacion import ReservaEvaluacion
from app.models.resultado_evaluacion import ResultadoEvaluacion
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso
from app.models.salario_base import SalarioBase
from app.models.salario_plus import SalarioPlus
from app.models.slot_encuentro import SlotEncuentro
from app.models.tarea import ComentarioTarea, Tarea
from app.models.tenant import Tenant
from app.models.turno_evaluacion import TurnoEvaluacion
from app.models.umbral_materia import UmbralMateria
from app.models.user import User

# ═════════════════════════════════════════════════════════════════════════════
# CONFIGURACIÓN — parámetros editables
# ═════════════════════════════════════════════════════════════════════════════

TENANT_SLUG = "utn-fra"
TENANT_NAME = "UTN FRA"
ADMIN_EMAIL = "luca@example.com"
ADMIN_PASSWORD = "lucapass"
DEFAULT_PASSWORD = "devpass123"  # misma contraseña para todos los usuarios dev
ALUMNOS_COUNT = 15               # cuántos alumnos generar

# ── Roles del dominio ────────────────────────────────────────────────────────
ALL_ROLES: list[tuple[str, str]] = [
    ("ALUMNO", "Estudiante que cursa materias"),
    ("TUTOR", "Auxiliar / ayudante de cátedra"),
    ("PROFESOR", "Docente a cargo de una o más comisiones"),
    ("COORDINADOR", "Responsable de un conjunto de materias o de una cohorte"),
    ("NEXO", "Rol de articulación / enlace transversal"),
    ("ADMIN", "Administrador del sistema dentro del tenant"),
    ("FINANZAS", "Responsable de liquidaciones y honorarios"),
]

# ── Permisos del sistema (mismo orden que seed original) ─────────────────────
ALL_PERMISOS: list[tuple[str, str, str, str]] = [
    ("calificaciones:importar", "calificaciones", "importar", "Importar calificaciones"),
    ("calificaciones:ver", "calificaciones", "ver", "Ver calificaciones"),
    ("estado:ver", "estado", "ver", "Ver estado de usuarios"),
    ("usuarios:gestionar", "usuarios", "gestionar", "Gestionar usuarios"),
    ("usuarios:ver", "usuarios", "ver", "Ver usuarios"),
    ("avisos:publicar", "avisos", "publicar", "Publicar avisos"),
    ("avisos:confirmar", "avisos", "confirmar", "Confirmar/acknowledge avisos"),
    ("comunicacion:enviar", "comunicacion", "enviar", "Enviar comunicaciones"),
    ("comunicacion:aprobar", "comunicacion", "aprobar", "Aprobar comunicaciones masivas"),
    ("atrasados:ver", "atrasados", "ver", "Ver análisis de atrasados"),
    ("correccion:detectar", "correccion", "detectar", "Detectar corrección"),
    ("encuentros:gestionar", "encuentros", "gestionar", "Gestionar encuentros"),
    ("guardias:registrar", "guardias", "registrar", "Registrar guardias"),
    ("tareas:gestionar", "tareas", "gestionar", "Gestionar tareas internas"),
    ("equipos:asignar", "equipos", "asignar", "Asignar equipos docentes"),
    ("auditoria:ver", "auditoria", "ver", "Ver auditoría"),
    ("tenant:configurar", "tenant", "configurar", "Configurar tenant"),
    ("estructura:gestionar", "estructura", "gestionar", "Gestionar estructura académica"),
    ("evaluaciones:gestionar", "evaluaciones", "gestionar", "Gestionar evaluaciones"),
    ("coloquios:gestionar", "coloquios", "gestionar", "Gestionar coloquios"),
    ("padron:importar", "padron", "importar", "Importar padrón"),
    ("padron:ver", "padron", "ver", "Ver padrón"),
    ("programas:gestionar", "programas", "gestionar", "Gestionar programas y fechas"),
    ("liquidaciones:ver", "liquidaciones", "ver", "Ver liquidaciones"),
    ("liquidaciones:gestionar", "liquidaciones", "gestionar", "Gestionar liquidaciones"),
    ("reportes:ver", "reportes", "ver", "Ver reportes"),
    ("perfil:ver", "perfil", "ver", "Ver propio perfil"),
    ("perfil:editar", "perfil", "editar", "Editar propio perfil"),
    ("mensajeria:ver", "mensajeria", "ver", "Ver mensajería"),
    ("mensajeria:enviar", "mensajeria", "enviar", "Enviar mensajes"),
]

# ── Matriz Rol→Permisos (alcance) ────────────────────────────────────────────
MATRIZ_ROL_PERMISOS: list[tuple[str, str, str]] = [
    # ALUMNO
    ("ALUMNO", "estado:ver", "global"),
    ("ALUMNO", "evaluaciones:gestionar", "propio"),
    ("ALUMNO", "coloquios:gestionar", "propio"),
    ("ALUMNO", "avisos:confirmar", "global"),
    ("ALUMNO", "perfil:ver", "propio"),
    ("ALUMNO", "perfil:editar", "propio"),
    ("ALUMNO", "mensajeria:ver", "propio"),
    ("ALUMNO", "mensajeria:enviar", "propio"),
    # TUTOR
    ("TUTOR", "avisos:confirmar", "global"),
    ("TUTOR", "atrasados:ver", "global"),
    ("TUTOR", "correccion:detectar", "global"),
    ("TUTOR", "encuentros:gestionar", "propio"),
    ("TUTOR", "guardias:registrar", "propio"),
    ("TUTOR", "perfil:ver", "propio"),
    ("TUTOR", "perfil:editar", "propio"),
    ("TUTOR", "mensajeria:ver", "propio"),
    ("TUTOR", "mensajeria:enviar", "propio"),
    # PROFESOR
    ("PROFESOR", "avisos:confirmar", "global"),
    ("PROFESOR", "calificaciones:importar", "propio"),
    ("PROFESOR", "calificaciones:ver", "propio"),
    ("PROFESOR", "atrasados:ver", "propio"),
    ("PROFESOR", "correccion:detectar", "propio"),
    ("PROFESOR", "comunicacion:enviar", "propio"),
    ("PROFESOR", "encuentros:gestionar", "propio"),
    ("PROFESOR", "guardias:registrar", "propio"),
    ("PROFESOR", "tareas:gestionar", "propio"),
    ("PROFESOR", "padron:ver", "propio"),
    ("PROFESOR", "perfil:ver", "propio"),
    ("PROFESOR", "perfil:editar", "propio"),
    ("PROFESOR", "mensajeria:ver", "propio"),
    ("PROFESOR", "mensajeria:enviar", "propio"),
    # COORDINADOR
    ("COORDINADOR", "avisos:confirmar", "global"),
    ("COORDINADOR", "avisos:publicar", "global"),
    ("COORDINADOR", "calificaciones:importar", "global"),
    ("COORDINADOR", "calificaciones:ver", "global"),
    ("COORDINADOR", "atrasados:ver", "global"),
    ("COORDINADOR", "correccion:detectar", "global"),
    ("COORDINADOR", "comunicacion:enviar", "global"),
    ("COORDINADOR", "comunicacion:aprobar", "global"),
    ("COORDINADOR", "encuentros:gestionar", "global"),
    ("COORDINADOR", "guardias:registrar", "global"),
    ("COORDINADOR", "tareas:gestionar", "global"),
    ("COORDINADOR", "equipos:asignar", "global"),
    ("COORDINADOR", "auditoria:ver", "global"),
    ("COORDINADOR", "padron:ver", "global"),
    ("COORDINADOR", "padron:importar", "global"),
    ("COORDINADOR", "programas:gestionar", "global"),
    ("COORDINADOR", "perfil:ver", "propio"),
    ("COORDINADOR", "perfil:editar", "propio"),
    ("COORDINADOR", "mensajeria:ver", "propio"),
    ("COORDINADOR", "mensajeria:enviar", "propio"),
    # ADMIN
    ("ADMIN", "avisos:confirmar", "global"),
    ("ADMIN", "avisos:publicar", "global"),
    ("ADMIN", "calificaciones:importar", "global"),
    ("ADMIN", "calificaciones:ver", "global"),
    ("ADMIN", "atrasados:ver", "global"),
    ("ADMIN", "correccion:detectar", "global"),
    ("ADMIN", "comunicacion:enviar", "global"),
    ("ADMIN", "comunicacion:aprobar", "global"),
    ("ADMIN", "encuentros:gestionar", "global"),
    ("ADMIN", "guardias:registrar", "global"),
    ("ADMIN", "tareas:gestionar", "global"),
    ("ADMIN", "equipos:asignar", "global"),
    ("ADMIN", "estructura:gestionar", "global"),
    ("ADMIN", "usuarios:gestionar", "global"),
    ("ADMIN", "auditoria:ver", "global"),
    ("ADMIN", "tenant:configurar", "global"),
    ("ADMIN", "padron:ver", "global"),
    ("ADMIN", "padron:importar", "global"),
    ("ADMIN", "programas:gestionar", "global"),
    ("ADMIN", "evaluaciones:gestionar", "global"),
    ("ADMIN", "coloquios:gestionar", "global"),
    ("ADMIN", "reportes:ver", "global"),
    ("ADMIN", "perfil:ver", "propio"),
    ("ADMIN", "perfil:editar", "propio"),
    ("ADMIN", "mensajeria:ver", "propio"),
    ("ADMIN", "mensajeria:enviar", "propio"),
    # FINANZAS
    ("FINANZAS", "avisos:confirmar", "global"),
    ("FINANZAS", "auditoria:ver", "global"),
    ("FINANZAS", "liquidaciones:ver", "global"),
    ("FINANZAS", "liquidaciones:gestionar", "global"),
    ("FINANZAS", "reportes:ver", "global"),
    ("FINANZAS", "perfil:ver", "propio"),
    ("FINANZAS", "perfil:editar", "propio"),
    ("FINANZAS", "mensajeria:ver", "propio"),
    ("FINANZAS", "mensajeria:enviar", "propio"),
    # NEXO
    ("NEXO", "avisos:confirmar", "global"),
    ("NEXO", "atrasados:ver", "propio"),
    ("NEXO", "comunicacion:enviar", "propio"),
    ("NEXO", "perfil:ver", "propio"),
    ("NEXO", "perfil:editar", "propio"),
    ("NEXO", "mensajeria:ver", "propio"),
    ("NEXO", "mensajeria:enviar", "propio"),
]

# ── Estructura académica ──────────────────────────────────────────────────────
CARRERAS: list[tuple[str, str]] = [
    ("TUPAD", "Tecnicatura Universitaria en Programación y Administración de Datos"),
    ("TUES", "Tecnicatura Universitaria en Entornos de Software"),
]

COHORTES: list[tuple[str, str, int]] = [
    ("MAR-2025", "MAR-2025", 2025),
    ("AGO-2025", "AGO-2025", 2025),
    ("MAR-2026", "MAR-2026", 2026),
]

MATERIAS: list[tuple[str, str, str | None, str]] = [
    ("PROG_I", "Programación I", "PROG", "TUPAD"),
    ("PROG_II", "Programación II", "PROG", "TUPAD"),
    ("BD_I", "Base de Datos I", "BD", "TUPAD"),
    ("MATE_I", "Matemática I", None, "TUPAD"),
    ("ING_SW", "Ingeniería de Software", "PROG", "TUES"),
    ("BD_II", "Base de Datos II", "BD", "TUES"),
    ("LAB_I", "Laboratorio de Software I", "LAB", "TUPAD"),
    ("LAB_II", "Laboratorio de Software II", "LAB", "TUES"),
]

# ── Usuarios de desarrollo (se crean si no existen) ──────────────────────────
DEV_USERS: list[dict[str, Any]] = [
    {"mail": "coordinador@example.com", "nombre": "María", "apellidos": "González", "rol": "COORDINADOR", "dni": "30123456"},
    {"mail": "profesor1@example.com", "nombre": "Carlos", "apellidos": "López", "rol": "PROFESOR", "dni": "27123456"},
    {"mail": "profesor2@example.com", "nombre": "Ana", "apellidos": "Martínez", "rol": "PROFESOR", "dni": "28123457"},
    {"mail": "tutor1@example.com", "nombre": "Diego", "apellidos": "Fernández", "rol": "TUTOR", "dni": "34123458"},
    {"mail": "tutor2@example.com", "nombre": "Laura", "apellidos": "Rodríguez", "rol": "TUTOR", "dni": "35123459"},
    {"mail": "finanzas@example.com", "nombre": "Roberto", "apellidos": "García", "rol": "FINANZAS", "dni": "25123460"},
    {"mail": "nexo@example.com", "nombre": "Sofía", "apellidos": "Díaz", "rol": "NEXO", "dni": "36123461"},
]

# ── Salarios ──────────────────────────────────────────────────────────────────
SALARIOS_BASE: list[tuple[str, float]] = [
    ("PROFESOR", 450_000.00),
    ("TUTOR", 280_000.00),
    ("COORDINADOR", 550_000.00),
    ("NEXO", 320_000.00),
]

SALARIOS_PLUS: list[tuple[str, str, str, float]] = [
    ("PROG", "PROFESOR", "Plus por materias de Programación", 50_000.00),
    ("BD", "PROFESOR", "Plus por materias de Base de Datos", 45_000.00),
    ("LAB", "PROFESOR", "Plus por materias de Laboratorio", 40_000.00),
    ("PROG", "TUTOR", "Plus por tutoría en Programación", 25_000.00),
    ("BD", "TUTOR", "Plus por tutoría en Base de Datos", 22_000.00),
]

# ═════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═════════════════════════════════════════════════════════════════════════════

_now = datetime.now(timezone.utc)


def _log(msg: str) -> None:
    print(f"  {msg}")


async def _get_or_none(session: AsyncSession, model: type, **filters: Any) -> Any:
    """Busca un registro existente según filtros."""
    result = await session.execute(select(model).filter_by(**filters))
    return result.unique().scalar_one_or_none()


async def _get_or_create(
    session: AsyncSession,
    model: type,
    filter_kw: dict[str, Any],
    create_kw: dict[str, Any] | None = None,
    label: str = "",
) -> tuple[Any, bool]:
    """Busca o crea un registro. Retorna (instancia, fue_creado)."""
    existing = await _get_or_none(session, model, **filter_kw)
    if existing is not None:
        if label:
            _log(f"→ {label} ya existe, saltando")
        return existing, False
    instance = model(**(create_kw or filter_kw))
    session.add(instance)
    await session.flush()
    if label:
        _log(f"✓ {label} creado")
    return instance, True


async def _get_all(session: AsyncSession, model: type) -> Sequence[Any]:
    """Retorna todos los registros de un modelo."""
    result = await session.execute(select(model))
    return list(result.unique().scalars().all())


def _random_nota() -> str:
    """Genera una nota al azar (entre 1 y 100)."""
    n = random.randint(1, 100)
    return str(n)


def _random_apellido() -> str:
    apellidos = [
        "Álvarez", "Benítez", "Castillo", "Cruz", "Domínguez",
        "Flores", "Giménez", "Heredia", "Ibarra", "Juárez",
        "Luna", "Mendoza", "Navarro", "Ojeda", "Pereyra",
        "Quiroga", "Roldán", "Sosa", "Torres", "Vega",
    ]
    return random.choice(apellidos)


def _random_nombre() -> str:
    nombres = [
        "Lucas", "Valentina", "Mateo", "Camila", "Benjamín",
        "Isabella", "Santiago", "Emma", "Facundo", "Martina",
        "Joaquín", "Catalina", "Tomás", "Victoria", "Nicolás",
    ]
    return random.choice(nombres)


# ═════════════════════════════════════════════════════════════════════════════
# SEED PRINCIPAL
# ═════════════════════════════════════════════════════════════════════════════


async def seed(quick: bool = False, alumnos_count: int = ALUMNOS_COUNT) -> None:
    """Ejecuta el seed completo.

    Args:
        quick: Si es True, solo crea la base (tenant, admin, roles, permisos).
        alumnos_count: Cantidad de alumnos a generar.
    """
    async with AsyncSessionLocal() as session:
        print("\n" + "=" * 50)
        print("  seed_dev.py -- Poblando base de desarrollo")
        print("=" * 50 + "\n")

        # ── 1. TENANT ───────────────────────────────────────────────────
        print("❶ Tenant")
        tenant, created = await _get_or_create(
            session, Tenant,
            {"slug": TENANT_SLUG},
            {"slug": TENANT_SLUG, "name": TENANT_NAME, "settings": {}},
            label=f"Tenant {TENANT_SLUG}",
        )
        if created:
            tenant.name = TENANT_NAME

        # ── 2. ROLES ────────────────────────────────────────────────────
        print("\n❷ Roles")
        roles: dict[str, Rol] = {}
        for nombre, descripcion in ALL_ROLES:
            rol, _ = await _get_or_create(
                session, Rol,
                {"nombre": nombre},
                {"nombre": nombre, "descripcion": descripcion},
                label=f"Rol {nombre}",
            )
            roles[nombre] = rol

        # ── 3. PERMISOS ─────────────────────────────────────────────────
        print("\n❸ Permisos")
        permisos: dict[str, Permiso] = {}
        for codigo, modulo, accion, descripcion in ALL_PERMISOS:
            p, _ = await _get_or_create(
                session, Permiso,
                {"codigo": codigo},
                {"codigo": codigo, "modulo": modulo, "accion": accion, "descripcion": descripcion},
                label=f"Permiso {codigo}",
            )
            permisos[codigo] = p

        # ── 4. ROL → PERMISOS ───────────────────────────────────────────
        print("\n❹ Asignación permisos → roles")
        asignados = 0
        for rol_nombre, permiso_codigo, alcance in MATRIZ_ROL_PERMISOS:
            if rol_nombre not in roles or permiso_codigo not in permisos:
                continue
            rp, created = await _get_or_create(
                session, RolPermiso,
                {"rol_id": roles[rol_nombre].id, "permiso_id": permisos[permiso_codigo].id},
                {"rol_id": roles[rol_nombre].id, "permiso_id": permisos[permiso_codigo].id, "alcance": alcance},
            )
            if created:
                asignados += 1
        _log(f"{asignados} relación(es) nueva(s) creada(s)")

        # ── 5. ADMIN USER ───────────────────────────────────────────────
        print("\n❺ Usuario admin")
        email_enc = encrypt_value(ADMIN_EMAIL)
        email_h = hash_email(ADMIN_EMAIL)
        pwd_h = hash_password(ADMIN_PASSWORD)

        admin_user, created = await _get_or_create(
            session, User,
            {"tenant_id": tenant.id, "email_hash": email_h},
            {
                "tenant_id": tenant.id,
                "email": email_enc,
                "email_hash": email_h,
                "password_hash": pwd_h,
                "nombre": "Luca",
                "apellidos": "Admin",
                "estado": EstadoUsuario.ACTIVO,
            },
            label=f"Admin {ADMIN_EMAIL}",
        )

        # Asignación ADMIN
        await _get_or_create(
            session, Asignacion,
            {"tenant_id": tenant.id, "usuario_id": admin_user.id, "rol_id": roles["ADMIN"].id},
            {"tenant_id": tenant.id, "usuario_id": admin_user.id, "rol_id": roles["ADMIN"].id, "desde": date.today()},
            label="Asignación ADMIN",
        )

        if quick:
            await session.commit()
            print("\n" + "=" * 50)
            print("  Seed QUICK completado.")
            print("=" * 50 + "\n")
            return

        # ═════════════════════════════════════════════════════════════════
        # FASE 2 — ESTRUCTURA ACADÉMICA
        # ═════════════════════════════════════════════════════════════════

        print("\n❻ Estructura académica")

        # Carreras
        carrera_ids: dict[str, Carrera] = {}
        for codigo, nombre in CARRERAS:
            c, _ = await _get_or_create(
                session, Carrera,
                {"tenant_id": tenant.id, "codigo": codigo},
                {"tenant_id": tenant.id, "codigo": codigo, "nombre": nombre, "estado": EstadoEntidad.ACTIVA},
                label=f"Carrera {codigo}",
            )
            carrera_ids[codigo] = c

        # Cohortes
        hoy = date.today()
        cohorte_ids: dict[str, Cohorte] = {}
        for nombre, slug, anio in COHORTES:
            carrera = carrera_ids["TUPAD"]
            vig_desde = date(anio, 3, 1) if "MAR" in nombre else date(anio, 8, 1)
            c, _ = await _get_or_create(
                session, Cohorte,
                {"tenant_id": tenant.id, "carrera_id": carrera.id, "nombre": nombre},
                {
                    "tenant_id": tenant.id, "carrera_id": carrera.id,
                    "nombre": nombre, "anio": anio,
                    "vig_desde": vig_desde,
                    "estado": EstadoEntidad.ACTIVA,
                },
                label=f"Cohorte {nombre}",
            )
            cohorte_ids[nombre] = c

        # Materias
        materia_ids: dict[str, Materia] = {}
        for codigo, nombre, grupo_plus, _carrera in MATERIAS:
            m, _ = await _get_or_create(
                session, Materia,
                {"tenant_id": tenant.id, "codigo": codigo},
                {
                    "tenant_id": tenant.id, "codigo": codigo,
                    "nombre": nombre, "grupo_plus": grupo_plus,
                    "estado": EstadoEntidad.ACTIVA,
                },
                label=f"Materia {codigo}",
            )
            materia_ids[codigo] = m

        # ═════════════════════════════════════════════════════════════════
        # FASE 3 — USUARIOS Y ASIGNACIONES
        # ═════════════════════════════════════════════════════════════════

        print("\n❼ Usuarios de desarrollo")

        dev_users_created: dict[str, User] = {}
        default_pwd = hash_password(DEFAULT_PASSWORD)

        for dev in DEV_USERS:
            dev_mail = dev["mail"]
            e_enc = encrypt_value(dev_mail)
            e_hash = hash_email(dev_mail)

            user, created = await _get_or_create(
                session, User,
                {"tenant_id": tenant.id, "email_hash": e_hash},
                {
                    "tenant_id": tenant.id,
                    "email": e_enc,
                    "email_hash": e_hash,
                    "password_hash": default_pwd,
                    "nombre": dev["nombre"],
                    "apellidos": dev["apellidos"],
                    "dni": encrypt_value(dev["dni"]),
                    "estado": EstadoUsuario.ACTIVO,
                },
                label=f"Usuario {dev['mail']}",
            )
            dev_users_created[dev["rol"]] = user

            # Asignación básica (sin contexto académico todavía)
            if dev["rol"] in roles:
                await _get_or_create(
                    session, Asignacion,
                    {"tenant_id": tenant.id, "usuario_id": user.id, "rol_id": roles[dev["rol"]].id},
                    {"tenant_id": tenant.id, "usuario_id": user.id, "rol_id": roles[dev["rol"]].id, "desde": hoy},
                    label=f"Asignación {dev['rol']} → {dev['mail']}",
                )

        # ── Alumnos ──────────────────────────────────────────────────
        print(f"\n❽ Alumnos ({alumnos_count})")
        alumnos: list[User] = []
        alumno_mail_map: dict[uuid.UUID, str] = {}  # user_id → email
        alumno_rol = roles["ALUMNO"]
        for i in range(alumnos_count):
            nombre = _random_nombre()
            apellido = _random_apellido()
            mail = f"alumno.{i+1}@example.com"
            e_enc = encrypt_value(mail)
            e_hash = hash_email(mail)

            user, created = await _get_or_create(
                session, User,
                {"tenant_id": tenant.id, "email_hash": e_hash},
                {
                    "tenant_id": tenant.id,
                    "email": e_enc,
                    "email_hash": e_hash,
                    "password_hash": default_pwd,
                    "nombre": nombre,
                    "apellidos": apellido,
                    "dni": encrypt_value(f"{40000000 + i}"),
                    "estado": EstadoUsuario.ACTIVO,
                },
            )
            if created:
                _log(f"  + {mail} ({nombre} {apellido})")
            alumnos.append(user)
            alumno_mail_map[user.id] = mail

            # Asignación ALUMNO sin contexto específico
            await _get_or_create(
                session, Asignacion,
                {"tenant_id": tenant.id, "usuario_id": user.id, "rol_id": alumno_rol.id},
                {"tenant_id": tenant.id, "usuario_id": user.id, "rol_id": alumno_rol.id, "desde": hoy},
            )

        # ── Asignaciones con contexto académico ──────────────────────
        print("\n❾ Asignaciones con contexto (equipo docente)")
        coordinador = dev_users_created.get("COORDINADOR")
        profesor1 = dev_users_created.get("PROFESOR")
        profesor2 = dev_users_created.get("PROFESOR")
        tutor1 = dev_users_created.get("TUTOR")
        tutor2 = dev_users_created.get("TUTOR")
        nexo_user = dev_users_created.get("NEXO")
        finanzas_user = dev_users_created.get("FINANZAS")

        # Asignación FINANZAS (tenant global, sin materia)
        if finanzas_user:
            await _get_or_create(
                session, Asignacion,
                {"tenant_id": tenant.id, "usuario_id": finanzas_user.id, "rol_id": roles["FINANZAS"].id},
                {"tenant_id": tenant.id, "usuario_id": finanzas_user.id, "rol_id": roles["FINANZAS"].id, "desde": hoy},
                label="Asignación FINANZAS (global)",
            )

        # Asignación NEXO (tenant global)
        if nexo_user:
            await _get_or_create(
                session, Asignacion,
                {"tenant_id": tenant.id, "usuario_id": nexo_user.id, "rol_id": roles["NEXO"].id},
                {"tenant_id": tenant.id, "usuario_id": nexo_user.id, "rol_id": roles["NEXO"].id, "desde": hoy},
                label="Asignación NEXO (global)",
            )

        cohorte_actual = cohorte_ids["MAR-2026"]
        carrera_tupad = carrera_ids["TUPAD"]
        carrera_tues = carrera_ids["TUES"]
        materias_tupad = [m for cod, m in materia_ids.items() if any(cm[3] == "TUPAD" for cm in MATERIAS if cm[0] == cod)]
        materias_tues = [m for cod, m in materia_ids.items() if any(cm[3] == "TUES" for cm in MATERIAS if cm[0] == cod)]

        # Coordinador → todas las materias de TUPAD
        if coordinador:
            for mat in materias_tupad:
                await _get_or_create(
                    session, Asignacion,
                    {"tenant_id": tenant.id, "usuario_id": coordinador.id, "rol_id": roles["COORDINADOR"].id, "materia_id": mat.id},
                    {"tenant_id": tenant.id, "usuario_id": coordinador.id, "rol_id": roles["COORDINADOR"].id,
                     "materia_id": mat.id, "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                     "comisiones": ["A", "B"], "desde": hoy},
                    label=f"COORDINADOR → {mat.codigo}",
                )

        # Profesor 1 → PROG_I, PROG_II, LAB_I (comisión A)
        if profesor1:
            for cod in ["PROG_I", "PROG_II", "LAB_I"]:
                if cod in materia_ids:
                    mat = materia_ids[cod]
                    await _get_or_create(
                        session, Asignacion,
                        {"tenant_id": tenant.id, "usuario_id": profesor1.id, "rol_id": roles["PROFESOR"].id, "materia_id": mat.id},
                        {"tenant_id": tenant.id, "usuario_id": profesor1.id, "rol_id": roles["PROFESOR"].id,
                         "materia_id": mat.id, "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                         "comisiones": ["A"], "responsable_id": coordinador and coordinador.id, "desde": hoy},
                        label=f"PROFESOR {profesor1.nombre} → {mat.codigo} [A]",
                    )

        # Profesor 2 → BD_I, MATE_I, BD_II (comisión B)
        if profesor2:
            for cod in ["BD_I", "MATE_I", "BD_II"]:
                if cod in materia_ids:
                    mat = materia_ids[cod]
                    carrera = carrera_tupad if mat in materias_tupad else carrera_tues
                    await _get_or_create(
                        session, Asignacion,
                        {"tenant_id": tenant.id, "usuario_id": profesor2.id, "rol_id": roles["PROFESOR"].id, "materia_id": mat.id},
                        {"tenant_id": tenant.id, "usuario_id": profesor2.id, "rol_id": roles["PROFESOR"].id,
                         "materia_id": mat.id, "carrera_id": carrera.id, "cohorte_id": cohorte_actual.id,
                         "comisiones": ["B"], "responsable_id": coordinador and coordinador.id, "desde": hoy},
                        label=f"PROFESOR {profesor2.nombre} → {mat.codigo} [B]",
                    )

        # Tutor 1 → PROG_I, LAB_I (comisión A)
        if tutor1:
            for cod in ["PROG_I", "LAB_I"]:
                if cod in materia_ids:
                    mat = materia_ids[cod]
                    await _get_or_create(
                        session, Asignacion,
                        {"tenant_id": tenant.id, "usuario_id": tutor1.id, "rol_id": roles["TUTOR"].id, "materia_id": mat.id},
                        {"tenant_id": tenant.id, "usuario_id": tutor1.id, "rol_id": roles["TUTOR"].id,
                         "materia_id": mat.id, "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                         "comisiones": ["A"], "responsable_id": profesor1 and profesor1.id, "desde": hoy},
                        label=f"TUTOR {tutor1.nombre} → {mat.codigo} [A]",
                    )

        # Tutor 2 → BD_I, MATE_I (comisión B)
        if tutor2:
            for cod in ["BD_I", "MATE_I"]:
                if cod in materia_ids:
                    mat = materia_ids[cod]
                    await _get_or_create(
                        session, Asignacion,
                        {"tenant_id": tenant.id, "usuario_id": tutor2.id, "rol_id": roles["TUTOR"].id, "materia_id": mat.id},
                        {"tenant_id": tenant.id, "usuario_id": tutor2.id, "rol_id": roles["TUTOR"].id,
                         "materia_id": mat.id, "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                         "comisiones": ["B"], "responsable_id": profesor2 and profesor2.id, "desde": hoy},
                        label=f"TUTOR {tutor2.nombre} → {mat.codigo} [B]",
                    )

        # ═════════════════════════════════════════════════════════════════
        # FASE 4 — SALARIOS
        # ═════════════════════════════════════════════════════════════════

        print("\n❿ Salarios")
        inicio_anio = date(2026, 1, 1)
        for rol_nombre, monto in SALARIOS_BASE:
            await _get_or_create(
                session, SalarioBase,
                {"tenant_id": tenant.id, "rol": rol_nombre, "desde": inicio_anio},
                {"tenant_id": tenant.id, "rol": rol_nombre, "monto": monto, "desde": inicio_anio},
                label=f"SalarioBase {rol_nombre} = ${monto:,.0f}",
            )

        for grupo, rol_nombre, desc, monto in SALARIOS_PLUS:
            await _get_or_create(
                session, SalarioPlus,
                {"tenant_id": tenant.id, "grupo": grupo, "rol": rol_nombre, "desde": inicio_anio},
                {"tenant_id": tenant.id, "grupo": grupo, "rol": rol_nombre,
                 "descripcion": desc, "monto": monto, "desde": inicio_anio},
                label=f"SalarioPlus {grupo}/{rol_nombre} = ${monto:,.0f}",
            )

        # ═════════════════════════════════════════════════════════════════
        # FASE 5 — PADRÓN Y CALIFICACIONES
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❶ Padrón y calificaciones")
        cargado_por = admin_user
        materias_con_padron = [materia_ids[cod] for cod in ["PROG_I", "BD_I", "MATE_I", "LAB_I"] if cod in materia_ids]

        # Dividir alumnos en 2 comisiones
        mid = len(alumnos) // 2
        alumnos_a = alumnos[:mid]
        alumnos_b = alumnos[mid:]

        for mat in materias_con_padron:
            # Crear versión de padrón
            vp, _ = await _get_or_create(
                session, VersionPadron,
                {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id, "activa": True},
                {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id,
                 "activa": True, "cargado_por": cargado_por.id},
                label=f"VersionPadron {mat.codigo}",
            )

            # Entradas del padrón
            for alumno in alumnos_a:
                mail = alumno_mail_map.get(alumno.id, "alumno@example.com")
                e_enc = encrypt_value(mail)
                e_hash = hash_email(mail)
                await _get_or_create(
                    session, EntradaPadron,
                    {"tenant_id": tenant.id, "version_id": vp.id, "email_hash": e_hash},
                    {"tenant_id": tenant.id, "version_id": vp.id,
                     "usuario_id": alumno.id,
                     "nombre": alumno.nombre, "apellidos": alumno.apellidos,
                     "email": e_enc, "email_hash": e_hash,
                     "comision": "A", "regional": "FRA"},
                )

            for alumno in alumnos_b:
                mail = alumno_mail_map.get(alumno.id, "alumno@example.com")
                e_enc = encrypt_value(mail)
                e_hash = hash_email(mail)
                await _get_or_create(
                    session, EntradaPadron,
                    {"tenant_id": tenant.id, "version_id": vp.id, "email_hash": e_hash},
                    {"tenant_id": tenant.id, "version_id": vp.id,
                     "usuario_id": alumno.id,
                     "nombre": alumno.nombre, "apellidos": alumno.apellidos,
                     "email": e_enc, "email_hash": e_hash,
                     "comision": "B", "regional": "FRA"},
                )

            _log(f"  {len(alumnos)} entradas en padrón de {mat.codigo}")

            # ── Calificaciones ─────────────────────────────────────────
            # Crear algunas actividades con notas
            actividades = ["TP1", "TP2", "Parcial1", "Parcial2"]
            for actividad in actividades:
                for alumno in alumnos[:10]:  # solo primeros 10 para no explotar
                    entrada = await _get_or_none(
                        session, EntradaPadron,
                        version_id=vp.id, usuario_id=alumno.id,
                    )
                    if entrada is None:
                        continue

                    nota = _random_nota()
                    await _get_or_create(
                        session, Calificacion,
                        {
                            "tenant_id": tenant.id,
                            "materia_id": mat.id,
                            "entrada_padron_id": entrada.id,
                            "actividad_nombre": actividad,
                            "nota": nota,
                            "origen": OrigenCalificacion.IMPORTADO,
                        },
                        {
                            "tenant_id": tenant.id, "materia_id": mat.id,
                            "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                            "entrada_padron_id": entrada.id,
                            "actividad_nombre": actividad,
                            "nota": nota, "es_numerica": True,
                            "origen": OrigenCalificacion.IMPORTADO,
                            "cargado_por": cargado_por.id,
                        },
                    )

            _log(f"  Calificaciones creadas para {mat.codigo}")

        # ── Umbrales ───────────────────────────────────────────────────
        print("\n❶❷ Umbrales de materia")
        asignaciones_prof = await _get_all(session, Asignacion)
        for asig in asignaciones_prof:
            if asig.materia_id and asig.rol_id == roles["PROFESOR"].id:
                await _get_or_create(
                    session, UmbralMateria,
                    {"tenant_id": tenant.id, "asignacion_id": asig.id},
                    {"tenant_id": tenant.id, "asignacion_id": asig.id,
                     "umbral_pct": 60, "updated_by_id": admin_user.id},
                )

        # ═════════════════════════════════════════════════════════════════
        # FASE 6 — ENCUENTROS Y GUARDIAS
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❸ Encuentros")
        for mat in materias_tupad[:3]:
            # Slot recurrente semanal
            asignaciones_prof_materia = [
                a for a in asignaciones_prof
                if a.materia_id == mat.id and a.rol_id == roles["PROFESOR"].id
            ]
            if not asignaciones_prof_materia:
                continue
            asig = asignaciones_prof_materia[0]

            slot, _ = await _get_or_create(
                session, SlotEncuentro,
                {"tenant_id": tenant.id, "asignacion_id": asig.id, "materia_id": mat.id, "titulo": f"Clase {mat.codigo}"},
                {"tenant_id": tenant.id, "asignacion_id": asig.id, "materia_id": mat.id,
                 "titulo": f"Clase {mat.codigo}", "hora": time(18, 0),
                 "dia_semana": DiaSemana.LUNES, "fecha_inicio": date(2026, 3, 9),
                 "cant_semanas": 16, "meet_url": f"https://meet.example.com/{mat.codigo.lower()}"},
                label=f"Slot {mat.codigo}",
            )

            # Generar algunas instancias pasadas
            for semana in range(1, min(6, slot.cant_semanas + 1)):
                fecha = slot.fecha_inicio + timedelta(weeks=semana - 1)
                if fecha >= hoy:
                    continue
                await _get_or_create(
                    session, InstanciaEncuentro,
                    {"tenant_id": tenant.id, "slot_id": slot.id, "materia_id": mat.id, "fecha": fecha, "hora": slot.hora},
                    {"tenant_id": tenant.id, "slot_id": slot.id, "materia_id": mat.id,
                     "fecha": fecha, "hora": slot.hora,
                     "titulo": f"{slot.titulo} #{semana}",
                     "estado": EstadoEncuentro.REALIZADO if semana < 5 else EstadoEncuentro.PROGRAMADO,
                     "meet_url": slot.meet_url},
                )

        # ── Guardias ──────────────────────────────────────────────────
        print("❶❹ Guardias")
        for mat in materias_tupad[:2]:
            asigs_tutor = [
                a for a in asignaciones_prof
                if a.materia_id == mat.id and a.rol_id == roles["TUTOR"].id
            ]
            if not asigs_tutor:
                continue
            asig = asigs_tutor[0]

            for dia in [DiaSemana.MARTES, DiaSemana.JUEVES]:
                await _get_or_create(
                    session, Guardia,
                    {"tenant_id": tenant.id, "asignacion_id": asig.id, "materia_id": mat.id},
                    {"tenant_id": tenant.id, "asignacion_id": asig.id, "materia_id": mat.id,
                     "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id,
                     "dia": dia, "horario": time(16, 0),
                     "estado": EstadoGuardia.PENDIENTE},
                )

        # ═════════════════════════════════════════════════════════════════
        # FASE 7 — AVISOS
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❺ Avisos")
        avisos_data = [
            ("Inicio de clases 2026", "Recordamos que las clases comienzan el 9 de marzo de 2026.", SeveridadAviso.INFO, AlcanceAviso.GLOBAL),
            ("Cierre de actas parciales", "El 15 de junio cierra el acta de parciales. Tengan las notas al día.", SeveridadAviso.ADVERTENCIA, AlcanceAviso.GLOBAL),
            ("Mantenimiento programado", "El sistema estará fuera de línea el sábado 20/06 de 2:00 a 4:00 AM.", SeveridadAviso.CRITICO, AlcanceAviso.GLOBAL),
            ("Recordatorio TP1 Programación I", "La fecha de entrega del TP1 es el 30/04. Sin prórroga.", SeveridadAviso.ADVERTENCIA, AlcanceAviso.POR_MATERIA),
        ]

        for titulo, cuerpo, severidad, alcance in avisos_data:
            kw = {
                "alcance": alcance, "severidad": severidad, "titulo": titulo, "cuerpo": cuerpo,
                "publicado_por": admin_user.id, "inicio_en": _now - timedelta(days=10),
            }
            if alcance == AlcanceAviso.POR_MATERIA and "Programación I" in titulo:
                mat = materia_ids["PROG_I"]
                kw["materia_id"] = mat.id

            await _get_or_create(
                session, Aviso,
                {"tenant_id": tenant.id, "titulo": titulo},
                {
                    "tenant_id": tenant.id,
                    **kw,
                },
                label=f"Aviso: {titulo[:40]}",
            )

        # ═════════════════════════════════════════════════════════════════
        # FASE 8 — TAREAS
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❻ Tareas internas")
        tareas_data = [
            ("Revisar entregas del TP2 de PROG_I", "Hay 5 entregas sin corregir de la comisión A.", profesor1, tutor1, materia_ids.get("PROG_I")),
            ("Actualizar programa de BD_I", "El programa debe reflejar el nuevo contenido de SQL Avanzado.", profesor2, tutor2, materia_ids.get("BD_I")),
            ("Preparar parcial LAB_I", "Diseñar el enunciado del 1er parcial de Laboratorio.", profesor1, None, materia_ids.get("LAB_I")),
        ]

        created_tareas = []
        for desc, detalle, asignado_por, asignado_a, materia in tareas_data:
            if asignado_a is None:
                asignado_a = asignado_por
            t, _ = await _get_or_create(
                session, Tarea,
                {"tenant_id": tenant.id, "descripcion": desc},
                {"tenant_id": tenant.id, "descripcion": desc,
                 "asignado_a": asignado_a.id, "asignado_por": asignado_por.id,
                 "materia_id": materia and materia.id,
                 "estado": EstadoTarea.PENDIENTE},
                label=f"Tarea: {desc[:35]}",
            )
            if _:
                created_tareas.append(t)

        # Comentarios en la primera tarea
        if created_tareas:
            t1 = created_tareas[0]
            await _get_or_create(
                session, ComentarioTarea,
                {"tenant_id": tenant.id, "tarea_id": t1.id, "autor_id": admin_user.id, "texto": "Revisando, priorizar las que tienen más de 2 semanas."},
                {"tenant_id": tenant.id, "tarea_id": t1.id, "autor_id": admin_user.id, "texto": "Revisando, priorizar las que tienen más de 2 semanas."},
            )

        # ═════════════════════════════════════════════════════════════════
        # FASE 9 — EVALUACIONES / COLOQUIOS
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❼ Evaluaciones y coloquios")
        for mat in [materia_ids.get(cod) for cod in ["PROG_I", "BD_I"] if cod in materia_ids]:
            ev, created = await _get_or_create(
                session, Evaluacion,
                {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id, "instancia": f"Coloquio Final {mat.codigo}"},
                {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id,
                 "tipo": TipoEvaluacion.COLOQUIO, "instancia": f"Coloquio Final {mat.codigo}",
                 "dias_disponibles": 5},
                label=f"Evaluación Coloquio {mat.codigo}",
            )

            if created:
                for dia_offset in range(3):
                    turno, _ = await _get_or_create(
                        session, TurnoEvaluacion,
                        {"tenant_id": tenant.id, "evaluacion_id": ev.id, "fecha_hora": _now + timedelta(days=30 + dia_offset, hours=10)},
                        {"tenant_id": tenant.id, "evaluacion_id": ev.id, "fecha_hora": _now + timedelta(days=30 + dia_offset, hours=10 + dia_offset), "cupo_maximo": 5},
                    )

                    # Algunos alumnos reservan
                    for alumno in alumnos[:3]:
                        await _get_or_create(
                            session, ReservaEvaluacion,
                            {"tenant_id": tenant.id, "turno_id": turno.id, "alumno_id": alumno.id},
                            {"tenant_id": tenant.id, "turno_id": turno.id, "alumno_id": alumno.id,
                             "estado": EstadoReserva.ACTIVA},
                        )

                # Padrón de coloquio
                for alumno in alumnos[:5]:
                    await _get_or_create(
                        session, PadronColoquio,
                        {"tenant_id": tenant.id, "evaluacion_id": ev.id, "alumno_id": alumno.id},
                        {"tenant_id": tenant.id, "evaluacion_id": ev.id, "alumno_id": alumno.id},
                    )

        # ═════════════════════════════════════════════════════════════════
        # FASE 10 — FECHAS ACADÉMICAS
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❽ Fechas académicas")
        for mat_cod, tipo, numero, periodo_str in [
            ("PROG_I", TipoEvaluacion.PARCIAL, 1, "2026-1"),
            ("PROG_I", TipoEvaluacion.PARCIAL, 2, "2026-1"),
            ("BD_I", TipoEvaluacion.PARCIAL, 1, "2026-1"),
            ("BD_I", TipoEvaluacion.TP, 1, "2026-1"),
            ("MATE_I", TipoEvaluacion.PARCIAL, 1, "2026-1"),
        ]:
            if mat_cod in materia_ids:
                mat = materia_ids[mat_cod]
                await _get_or_create(
                    session, FechaAcademica,
                    {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id, "titulo": f"{tipo.value} #{numero}"},
                    {"tenant_id": tenant.id, "materia_id": mat.id, "cohorte_id": cohorte_actual.id,
                     "tipo": tipo, "numero": numero, "periodo": periodo_str,
                     "fecha": date(2026, 5, min(15 + numero * 15, 30)), "titulo": f"{tipo.value} #{numero}"},
                )

        # ═════════════════════════════════════════════════════════════════
        # FASE 11 — PROGRAMAS DE MATERIA
        # ═════════════════════════════════════════════════════════════════

        print("\n❶❾ Programas de materia")
        for mat_cod in ["PROG_I", "BD_I", "MATE_I"]:
            if mat_cod in materia_ids:
                mat = materia_ids[mat_cod]
                await _get_or_create(
                    session, ProgramaMateria,
                    {"tenant_id": tenant.id, "materia_id": mat.id, "carrera_id": carrera_tupad.id, "cohorte_id": cohorte_actual.id, "titulo": f"Programa {mat.nombre}"},
                    {"tenant_id": tenant.id, "materia_id": mat.id, "carrera_id": carrera_tupad.id,
                     "cohorte_id": cohorte_actual.id, "titulo": f"Programa {mat.nombre}",
                     "referencia_archivo": f"programas/{mat.codigo.lower()}_2026.pdf"},
                )

        # ═════════════════════════════════════════════════════════════════
        # FASE 12 — LIQUIDACIONES
        # ═════════════════════════════════════════════════════════════════

        print("\n❷⓿ Liquidaciones")
        periodo = "2026-06"
        prof1_asigs = [a for a in asignaciones_prof if a.usuario_id == (profesor1 and profesor1.id)]
        prof2_asigs = [a for a in asignaciones_prof if a.usuario_id == (profesor2 and profesor2.id)]

        for usuario, nombre, asigs, es_nexo, rol_str in [
            (profesor1, "Carlos López", prof1_asigs, False, "PROFESOR"),
            (profesor2, "Ana Martínez", prof2_asigs, False, "PROFESOR"),
            (tutor1, "Diego Fernández", [], False, "TUTOR"),
            (nexo_user, "Sofía Díaz", [], True, "NEXO"),
        ]:
            if usuario is None:
                continue
            comisiones = list({c for a in asigs for c in a.comisiones})
            monto_base = {"PROFESOR": 450_000.00, "TUTOR": 280_000.00, "NEXO": 0.00}.get(rol_str, 0)
            monto_plus = sum(m for g, r, _, m in SALARIOS_PLUS if r == rol_str and any(
                materia_ids.get(cod) and materia_ids[cod].grupo_plus == g
                for cod, *_ in MATERIAS
                for a in asigs
                if a.materia_id == materia_ids.get(cod, object()).id
            )) if not es_nexo else 0

            total = 0 if es_nexo else (monto_base + monto_plus)
            await _get_or_create(
                session, Liquidacion,
                {"tenant_id": tenant.id, "periodo": periodo, "usuario_id": usuario.id},
                {"tenant_id": tenant.id, "cohorte_id": cohorte_actual.id,
                 "periodo": periodo, "usuario_id": usuario.id,
                 "rol": rol_str,
                 "comisiones": comisiones, "monto_base": monto_base,
                 "monto_plus": monto_plus, "total": total,
                 "es_nexo": es_nexo, "excluido_por_factura": es_nexo,
                 "estado": EstadoLiquidacion.ABIERTA},
                label=f"Liquidación {nombre} ({periodo})",
            )

        # ═════════════════════════════════════════════════════════════════
        # FASE 13 — COMUNICACIONES
        # ═════════════════════════════════════════════════════════════════

        print("\n❷❶ Comunicaciones")
        if profesor1:
            lote = uuid.uuid4()
            for alumno in alumnos[:3]:
                mail = alumno_mail_map.get(alumno.id, "alumno@example.com")
                await _get_or_create(
                    session, Comunicacion,
                    {"tenant_id": tenant.id, "lote_id": lote, "destinatario": encrypt_value(mail), "asunto": "Recordatorio TP1"},
                    {"tenant_id": tenant.id, "enviado_por": profesor1.id, "lote_id": lote,
                     "materia_id": materia_ids["PROG_I"].id,
                     "destinatario": encrypt_value(mail), "asunto": "Recordatorio TP1",
                     "cuerpo": "Estimado alumno, recordamos que el TP1 vence el 30/04.",
                     "estado": EstadoComunicacion.ENVIADO, "enviado_at": _now - timedelta(days=5)},
                )

        # ═════════════════════════════════════════════════════════════════
        # FASE 14 — MENSAJERÍA INTERNA
        # ═════════════════════════════════════════════════════════════════

        print("\n❷❷ Mensajería interna")
        if coordinador and profesor1:
            hilo, created = await _get_or_create(
                session, HiloMensaje,
                {"tenant_id": tenant.id, "asunto": "Consulta sobre TP1 de Programación I"},
                {"tenant_id": tenant.id, "asunto": "Consulta sobre TP1 de Programación I",
                 "participantes": [str(coordinador.id), str(profesor1.id)]},
                label="Hilo: Consulta TP1",
            )

            if created:
                session.add_all([
                    Mensaje(tenant_id=tenant.id, hilo_id=hilo.id, remitente_id=profesor1.id,
                            contenido="Hola María, consulta sobre la fecha de entrega del TP1. ¿Podemos extenderla una semana?"),
                    Mensaje(tenant_id=tenant.id, hilo_id=hilo.id, remitente_id=coordinador.id,
                            contenido="Carlos, no hay problema. Aprobado. Extendemos al 7/05.",
                            leido_at=_now),
                    Mensaje(tenant_id=tenant.id, hilo_id=hilo.id, remitente_id=profesor1.id,
                            contenido="Perfecto, gracias. Actualizo el campus."),
                ])
                _log("  + 3 mensajes en hilo")

        # ═════════════════════════════════════════════════════════════════
        # COMMIT
        # ═════════════════════════════════════════════════════════════════

        await session.commit()

        print("\n" + "=" * 55)
        print("  [OK] SEED COMPLETADO")
        print("=" * 55)
        print(f"\n  Tenant:     {TENANT_SLUG}")
        print(f"  Admin:      {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
        print(f"  Pass (dev): {DEFAULT_PASSWORD}")
        print(f"\n  Usuarios creados:")
        for dev in DEV_USERS:
            print(f"    • {dev['mail']} → {dev['rol']}")
        print(f"    • {alumnos_count} alumnos (alumno.1@example.com … alumno.{alumnos_count}@example.com)")
        print(f"\n  Login: POST /api/v1/auth/login")
        print(f"  Header: X-Tenant-ID opcional (se resuelve del email)")
        print("═" * 55)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed de desarrollo para activia-trace")
    parser.add_argument("--quick", action="store_true", help="Solo base (tenant, admin, roles, permisos)")
    parser.add_argument("--alumnos", type=int, default=ALUMNOS_COUNT, help=f"Cantidad de alumnos (default: {ALUMNOS_COUNT})")
    args = parser.parse_args()

    asyncio.run(seed(quick=args.quick, alumnos_count=args.alumnos))


if __name__ == "__main__":
    main()

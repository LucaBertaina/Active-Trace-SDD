"""Seed de desarrollo: crea tenant, admin, permisos y asignación.

Uso:
    python seed_dev.py

Requiere que la base esté migrada (``alembic upgrade head``) y que
``.env`` tenga credenciales válidas.
"""

import asyncio
import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, Base, engine
from app.core.security import encrypt_value, hash_email, hash_password
from app.models.asignacion import Asignacion
from app.models.enums import EstadoUsuario
from app.models.permiso import Permiso
from app.models.rol import Rol
from app.models.rol_permiso import RolPermiso
from app.models.tenant import Tenant
from app.models.user import User

# ── Config ───────────────────────────────────────────────────────────
TENANT_SLUG = "utn-fra"
TENANT_NAME = "UTN FRA"
ADMIN_EMAIL = "luca@example.com"
ADMIN_PASSWORD = "lucapass"
ADMIN_NOMBRE = "Luca"
ADMIN_APELLIDOS = "Admin"

# Todos los permisos del sistema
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

async def seed() -> None:
    async with AsyncSessionLocal() as session:
        # ── 1. Tenant ────────────────────────────────────────────────
        result = await session.execute(
            select(Tenant).where(Tenant.slug == TENANT_SLUG)
        )
        tenant = result.scalar_one_or_none()
        if not tenant:
            tenant = Tenant(
                slug=TENANT_SLUG,
                name=TENANT_NAME,
                settings={},
            )
            session.add(tenant)
            await session.flush()
            print(f"OK Tenant creado: {tenant.slug} (id={tenant.id})")
        else:
            print(f"-> Tenant ya existe: {tenant.slug}")

        # ── 2. Rol ADMIN ─────────────────────────────────────────────
        result = await session.execute(
            select(Rol).where(Rol.nombre == "ADMIN")
        )
        rol = result.scalar_one_or_none()
        if not rol:
            rol = Rol(
                nombre="ADMIN",
                descripcion="Administrador del sistema — acceso total",
            )
            session.add(rol)
            await session.flush()
            print(f"OK Rol creado: {rol.nombre} (id={rol.id})")
        else:
            print(f"-> Rol ya existe: {rol.nombre}")

        # ── 3. Permisos ──────────────────────────────────────────────
        permisos_creados = 0
        for codigo, modulo, accion, descripcion in ALL_PERMISOS:
            result = await session.execute(
                select(Permiso).where(Permiso.codigo == codigo)
            )
            permiso = result.scalar_one_or_none()
            if not permiso:
                permiso = Permiso(
                    codigo=codigo,
                    modulo=modulo,
                    accion=accion,
                    descripcion=descripcion,
                )
                session.add(permiso)
                await session.flush()
                permisos_creados += 1
        if permisos_creados:
            print(f"OK {permisos_creados} permisos creados")
        else:
            print("-> Todos los permisos ya existen")

        # ── 4. Asignar todos los permisos al rol ADMIN ───────────────
        asignados = 0
        result = await session.execute(select(Permiso))
        all_permisos = result.scalars().all()
        for permiso in all_permisos:
            result = await session.execute(
                select(RolPermiso).where(
                    RolPermiso.rol_id == rol.id,
                    RolPermiso.permiso_id == permiso.id,
                )
            )
            rp = result.scalar_one_or_none()
            if not rp:
                session.add(RolPermiso(
                    rol_id=rol.id,
                    permiso_id=permiso.id,
                    alcance="global",
                ))
                asignados += 1
        if asignados:
            print(f"OK {asignados} permisos asignados al rol ADMIN")
        else:
            print("-> Todos los permisos ya estaban asignados")

        # ── 5. Usuario admin ─────────────────────────────────────────
        email_encrypted = encrypt_value(ADMIN_EMAIL)
        email_hash = hash_email(ADMIN_EMAIL)
        password_hash = hash_password(ADMIN_PASSWORD)

        result = await session.execute(
            select(User).where(
                User.tenant_id == tenant.id,
                User.email_hash == email_hash,
            )
        )
        user = result.scalar_one_or_none()
        if not user:
            user = User(
                tenant_id=tenant.id,
                email=email_encrypted,
                email_hash=email_hash,
                password_hash=password_hash,
                nombre=ADMIN_NOMBRE,
                apellidos=ADMIN_APELLIDOS,
                estado=EstadoUsuario.ACTIVO,
            )
            session.add(user)
            await session.flush()
            print(f"OK Usuario creado: {ADMIN_EMAIL} (id={user.id})")
        else:
            print(f"-> Usuario ya existe: {ADMIN_EMAIL}")

        # ── 6. Asignación ADMIN ──────────────────────────────────────
        result = await session.execute(
            select(Asignacion).where(
                Asignacion.tenant_id == tenant.id,
                Asignacion.usuario_id == user.id,
                Asignacion.rol_id == rol.id,
            )
        )
        asignacion = result.scalar_one_or_none()
        if not asignacion:
            asignacion = Asignacion(
                tenant_id=tenant.id,
                usuario_id=user.id,
                rol_id=rol.id,
                desde=date.today(),
            )
            session.add(asignacion)
            await session.flush()
            print(f"OK Asignación ADMIN creada")
        else:
            print("-> Asignación ADMIN ya existe")

        await session.commit()
        print("\n=== Seed completado.")
        print(f"   Login: POST /api/v1/auth/login")
        print(f"   Email: {ADMIN_EMAIL}")
        print(f"   Pass:  {ADMIN_PASSWORD}")
        print(f"   X-Tenant-ID opcional (se resuelve del email si no se envía)")


if __name__ == "__main__":
    asyncio.run(seed())

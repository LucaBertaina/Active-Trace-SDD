"""003_create_rol_permiso_rol_permiso_tables

Revision ID: 2e0bd65bc346
Revises: 1d0db959535a
Create Date: 2026-06-08 12:00:00.000000

Seed data: 7 roles, 20 permissions, complete RolPermiso matrix from §3.3.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2e0bd65bc346"
down_revision: Union[str, Sequence[str], None] = "1d0db959535a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ── Permission definitions (codigo, modulo, accion, descripcion) ────────────

PERMISOS = [
    ("estado:ver", "estado", "ver", "Ver estado académico propio"),
    ("evaluaciones:reservar", "evaluaciones", "reservar", "Reservar instancia de evaluación"),
    ("avisos:confirmar", "avisos", "confirmar", "Confirmar avisos (acknowledgment)"),
    ("calificaciones:importar", "calificaciones", "importar", "Importar calificaciones"),
    ("atrasados:ver", "atrasados", "ver", "Ver alumnos atrasados"),
    ("correccion:detectar", "correccion", "detectar", "Detectar entregas sin corregir"),
    ("comunicacion:enviar", "comunicacion", "enviar", "Enviar comunicaciones a alumnos"),
    ("comunicacion:aprobar", "comunicacion", "aprobar", "Aprobar comunicaciones masivas"),
    ("encuentros:gestionar", "encuentros", "gestionar", "Gestionar encuentros"),
    ("guardias:registrar", "guardias", "registrar", "Registrar guardias"),
    ("tareas:gestionar", "tareas", "gestionar", "Gestionar tareas internas"),
    ("avisos:publicar", "avisos", "publicar", "Publicar avisos"),
    ("equipos:asignar", "equipos", "asignar", "Gestionar equipos docentes"),
    ("estructura:gestionar", "estructura", "gestionar", "Gestionar estructura académica"),
    ("usuarios:gestionar", "usuarios", "gestionar", "Gestionar usuarios del tenant"),
    ("auditoria:ver", "auditoria", "ver", "Ver auditoría"),
    ("liquidaciones:grilla", "liquidaciones", "grilla", "Operar grilla salarial"),
    ("liquidaciones:calcular", "liquidaciones", "calcular", "Calcular/cerrar liquidaciones"),
    ("liquidaciones:facturas", "liquidaciones", "facturas", "Gestionar facturas"),
    ("tenant:configurar", "tenant", "configurar", "Configurar el tenant"),
]

# ── Rol definitions (nombre, descripcion) ───────────────────────────────────

ROLES = [
    ("ALUMNO", "Estudiante que cursa materias"),
    ("TUTOR", "Auxiliar / ayudante de cátedra"),
    ("PROFESOR", "Docente a cargo de una o más comisiones"),
    ("COORDINADOR", "Responsable de un conjunto de materias o de una cohorte"),
    ("NEXO", "Rol de articulación / enlace transversal"),
    ("ADMIN", "Administrador del sistema dentro del tenant"),
    ("FINANZAS", "Responsable de liquidaciones y honorarios"),
]

# ── RolPermiso matrix: (role_name, permiso_codigo, alcance) ────────────────

ROL_PERMISOS = [
    # ALUMNO
    ("ALUMNO", "estado:ver", "global"),
    ("ALUMNO", "evaluaciones:reservar", "global"),
    ("ALUMNO", "avisos:confirmar", "global"),
    # TUTOR
    ("TUTOR", "avisos:confirmar", "global"),
    ("TUTOR", "atrasados:ver", "global"),
    ("TUTOR", "correccion:detectar", "global"),
    ("TUTOR", "encuentros:gestionar", "global"),
    ("TUTOR", "guardias:registrar", "propio"),
    # PROFESOR
    ("PROFESOR", "avisos:confirmar", "global"),
    ("PROFESOR", "calificaciones:importar", "propio"),
    ("PROFESOR", "atrasados:ver", "propio"),
    ("PROFESOR", "correccion:detectar", "propio"),
    ("PROFESOR", "comunicacion:enviar", "propio"),
    ("PROFESOR", "encuentros:gestionar", "propio"),
    ("PROFESOR", "guardias:registrar", "propio"),
    ("PROFESOR", "tareas:gestionar", "propio"),
    # COORDINADOR
    ("COORDINADOR", "avisos:confirmar", "global"),
    ("COORDINADOR", "calificaciones:importar", "global"),
    ("COORDINADOR", "atrasados:ver", "global"),
    ("COORDINADOR", "correccion:detectar", "global"),
    ("COORDINADOR", "comunicacion:enviar", "global"),
    ("COORDINADOR", "comunicacion:aprobar", "global"),
    ("COORDINADOR", "encuentros:gestionar", "global"),
    ("COORDINADOR", "guardias:registrar", "global"),
    ("COORDINADOR", "tareas:gestionar", "global"),
    ("COORDINADOR", "avisos:publicar", "global"),
    ("COORDINADOR", "equipos:asignar", "global"),
    ("COORDINADOR", "auditoria:ver", "global"),
    # NEXO — no permissions (PA-25)
    # ADMIN
    ("ADMIN", "avisos:confirmar", "global"),
    ("ADMIN", "calificaciones:importar", "global"),
    ("ADMIN", "atrasados:ver", "global"),
    ("ADMIN", "correccion:detectar", "global"),
    ("ADMIN", "comunicacion:enviar", "global"),
    ("ADMIN", "comunicacion:aprobar", "global"),
    ("ADMIN", "encuentros:gestionar", "global"),
    ("ADMIN", "guardias:registrar", "global"),
    ("ADMIN", "tareas:gestionar", "global"),
    ("ADMIN", "avisos:publicar", "global"),
    ("ADMIN", "equipos:asignar", "global"),
    ("ADMIN", "estructura:gestionar", "global"),
    ("ADMIN", "usuarios:gestionar", "global"),
    ("ADMIN", "auditoria:ver", "global"),
    ("ADMIN", "tenant:configurar", "global"),
    # FINANZAS
    ("FINANZAS", "avisos:confirmar", "global"),
    ("FINANZAS", "auditoria:ver", "global"),
    ("FINANZAS", "liquidaciones:grilla", "global"),
    ("FINANZAS", "liquidaciones:calcular", "global"),
    ("FINANZAS", "liquidaciones:facturas", "global"),
]


def upgrade() -> None:
    """Create rol, permiso, rol_permiso tables and seed data."""

    # ── Create rol table ─────────────────────────────────────────────────
    op.create_table(
        "rol",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("nombre", sa.String(length=20), nullable=False),
        sa.Column("descripcion", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nombre", name="uq_rol_nombre"),
    )

    # ── Create permiso table ─────────────────────────────────────────────
    op.create_table(
        "permiso",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("codigo", sa.String(length=100), nullable=False),
        sa.Column("modulo", sa.String(length=50), nullable=False),
        sa.Column("accion", sa.String(length=50), nullable=False),
        sa.Column("descripcion", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo", name="uq_permiso_codigo"),
    )

    # ── Create rol_permiso table ─────────────────────────────────────────
    op.create_table(
        "rol_permiso",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("rol_id", sa.UUID(), nullable=False),
        sa.Column("permiso_id", sa.UUID(), nullable=False),
        sa.Column("alcance", sa.String(length=10), nullable=False, server_default="global"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["rol_id"], ["rol.id"], name="fk_rol_permiso_rol_id"),
        sa.ForeignKeyConstraint(["permiso_id"], ["permiso.id"], name="fk_rol_permiso_permiso_id"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rol_id", "permiso_id", name="uq_rol_permiso_pair"),
        sa.CheckConstraint("alcance IN ('propio', 'global')", name="ck_rol_permiso_alcance"),
    )

    # ── Seed roles ───────────────────────────────────────────────────────
    import uuid
    from datetime import datetime, timezone

    conn = op.get_bind()

    rol_ids = {}
    for nombre, descripcion in ROLES:
        rid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        conn.execute(
            sa.text(
                """INSERT INTO rol (id, nombre, descripcion, is_active, created_at, updated_at)
                   VALUES (:id, :nombre, :descripcion, true, :now, :now)"""
            ),
            {"id": rid, "nombre": nombre, "descripcion": descripcion, "now": now},
        )
        rol_ids[nombre] = rid

    # ── Seed permissions ──────────────────────────────────────────────────
    permiso_ids = {}
    for codigo, modulo, accion, descripcion in PERMISOS:
        pid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        conn.execute(
            sa.text(
                """INSERT INTO permiso (id, codigo, modulo, accion, descripcion, is_active, created_at, updated_at)
                   VALUES (:id, :codigo, :modulo, :accion, :descripcion, true, :now, :now)"""
            ),
            {
                "id": pid,
                "codigo": codigo,
                "modulo": modulo,
                "accion": accion,
                "descripcion": descripcion,
                "now": now,
            },
        )
        permiso_ids[codigo] = pid

    # ── Seed rol_permiso assignments ──────────────────────────────────────
    now = datetime.now(timezone.utc)
    for role_name, permiso_codigo, alcance in ROL_PERMISOS:
        rpid = uuid.uuid4()
        conn.execute(
            sa.text(
                """INSERT INTO rol_permiso (id, rol_id, permiso_id, alcance, created_at, updated_at)
                   VALUES (:id, :rol_id, :permiso_id, :alcance, :now, :now)"""
            ),
            {
                "id": rpid,
                "rol_id": rol_ids[role_name],
                "permiso_id": permiso_ids[permiso_codigo],
                "alcance": alcance,
                "now": now,
            },
        )


def downgrade() -> None:
    """Drop rol_permiso, permiso, and rol tables."""
    op.drop_table("rol_permiso")
    op.drop_table("permiso")
    op.drop_table("rol")

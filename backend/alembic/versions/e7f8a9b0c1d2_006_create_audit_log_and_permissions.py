"""006_create_audit_log_and_permissions

Creates the ``audit_log`` table (append-only audit trail), a PostgreSQL
trigger that rejects UPDATE/DELETE, and seeds two new permissions:

- ``impersonacion:usar`` — assigned to ADMIN.
- ``auditoria:consultar`` — assigned to ADMIN and COORDINADOR.

Revision ID: e7f8a9b0c1d2
Revises: a1b2c3d4e5f6
Create Date: 2026-06-09 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "e7f8a9b0c1d2"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ── New permission definitions ──────────────────────────────────────────────

NEW_PERMISOS = [
    ("impersonacion:usar", "impersonacion", "usar",
     "Usar la funcionalidad de impersonación"),
    ("auditoria:consultar", "auditoria", "consultar",
     "Consultar el registro de auditoría"),
]

# ── RolPermiso assignments for new permissions ──────────────────────────────
# (role_name, permiso_codigo, alcance)

NEW_ROL_PERMISOS = [
    ("ADMIN", "impersonacion:usar", "global"),
    ("ADMIN", "auditoria:consultar", "global"),
    ("COORDINADOR", "auditoria:consultar", "global"),
]


# ── Append-only trigger SQL ────────────────────────────────────────────────

APPEND_ONLY_FUNCTION = """
CREATE OR REPLACE FUNCTION audit_log_append_only()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only: UPDATE/DELETE not allowed';
END;
$$ LANGUAGE plpgsql;
"""

APPEND_ONLY_TRIGGER = """
CREATE TRIGGER trg_audit_log_append_only
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_log_append_only();
"""


def upgrade() -> None:
    """Create audit_log table, trigger, indices, and seed new permissions."""

    # ── Create audit_log table ──────────────────────────────────────────
    op.create_table(
        "audit_log",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("fecha_hora", sa.TIMESTAMP(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("actor_id", sa.UUID(), nullable=False),
        sa.Column("impersonado_id", sa.UUID(), nullable=True),
        sa.Column("materia_id", sa.UUID(), nullable=True),
        sa.Column("accion", sa.String(length=50), nullable=False),
        sa.Column("detalle", postgresql.JSONB, nullable=True),
        sa.Column("filas_afectadas", sa.Integer(), nullable=False,
                  server_default="0"),
        sa.Column("ip", sa.String(length=45), nullable=False),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"],
                                name="fk_audit_log_tenant_id"),
        sa.ForeignKeyConstraint(["actor_id"], ["user.id"],
                                name="fk_audit_log_actor_id"),
        sa.ForeignKeyConstraint(["impersonado_id"], ["user.id"],
                                name="fk_audit_log_impersonado_id"),
        sa.ForeignKeyConstraint(["materia_id"], ["materia.id"],
                                name="fk_audit_log_materia_id"),
    )

    # ── Create indices ──────────────────────────────────────────────────
    op.create_index(
        "ix_audit_log_tenant_fecha",
        "audit_log",
        [sa.text("tenant_id"), sa.text("fecha_hora DESC")],
    )
    op.create_index(
        "ix_audit_log_tenant_accion",
        "audit_log",
        ["tenant_id", "accion"],
    )
    op.create_index(
        "ix_audit_log_tenant_actor",
        "audit_log",
        ["tenant_id", "actor_id"],
    )

    # ── Create append-only trigger ──────────────────────────────────────
    op.execute(APPEND_ONLY_FUNCTION)
    op.execute(APPEND_ONLY_TRIGGER)

    # ── Seed new permissions ────────────────────────────────────────────
    import uuid
    from datetime import datetime, timezone

    conn = op.get_bind()

    # Look up existing role IDs by nombre
    rol_rows = conn.execute(
        sa.text("SELECT nombre, id FROM rol")
    ).fetchall()
    rol_ids = {row[0]: row[1] for row in rol_rows}

    # Insert new permissions and collect their IDs
    permiso_ids = {}
    for codigo, modulo, accion, descripcion in NEW_PERMISOS:
        pid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        conn.execute(
            sa.text(
                """INSERT INTO permiso (id, codigo, modulo, accion, descripcion,
                                        is_active, created_at, updated_at)
                   VALUES (:id, :codigo, :modulo, :accion, :descripcion,
                           true, :now, :now)"""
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

    # Insert RolPermiso assignments
    now = datetime.now(timezone.utc)
    for role_name, permiso_codigo, alcance in NEW_ROL_PERMISOS:
        rpid = uuid.uuid4()
        conn.execute(
            sa.text(
                """INSERT INTO rol_permiso (id, rol_id, permiso_id, alcance,
                                            created_at, updated_at)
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
    """Drop audit_log table and remove seeded permissions."""

    # ── Drop trigger and function ───────────────────────────────────────
    op.execute("DROP TRIGGER IF EXISTS trg_audit_log_append_only ON audit_log")
    op.execute("DROP FUNCTION IF EXISTS audit_log_append_only()")

    # ── Drop indices ────────────────────────────────────────────────────
    op.drop_index("ix_audit_log_tenant_actor", table_name="audit_log")
    op.drop_index("ix_audit_log_tenant_accion", table_name="audit_log")
    op.drop_index("ix_audit_log_tenant_fecha", table_name="audit_log")

    # ── Drop table ──────────────────────────────────────────────────────
    op.drop_table("audit_log")

    # ── Remove seeded permissions and their RolPermiso entries ──────────
    conn = op.get_bind()

    for codigo, _modulo, _accion, _descripcion in NEW_PERMISOS:
        # Delete RolPermiso entries for this permission
        conn.execute(
            sa.text(
                "DELETE FROM rol_permiso WHERE permiso_id = ("
                "  SELECT id FROM permiso WHERE codigo = :codigo"
                ")"
            ),
            {"codigo": codigo},
        )
        # Delete the permission itself
        conn.execute(
            sa.text("DELETE FROM permiso WHERE codigo = :codigo"),
            {"codigo": codigo},
        )

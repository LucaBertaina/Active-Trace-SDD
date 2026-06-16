"""017_seed_liquidaciones_permissions

Seeds 5 new permissions for the liquidaciones module and assigns them
to FINANZAS and ADMIN roles per the C-18 design (D7):

Permisos:
  - ``liquidaciones:ver`` → FINANZAS, ADMIN (read-only)
  - ``liquidaciones:cerrar`` → FINANZAS
  - ``liquidaciones:exportar`` → FINANZAS
  - ``liquidaciones:configurar-salarios`` → FINANZAS
  - ``liquidaciones:gestionar-facturas`` → FINANZAS

Note: ``liquidaciones:calcular`` was already seeded in migration 003
and is already assigned to FINANZAS — not duplicated here.

Revision ID: d5e6f7a8b9c0
Revises: 33b54e9e12d6
Create Date: 2026-06-15 20:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "d5e6f7a8b9c0"
down_revision: Union[str, Sequence[str], None] = "33b54e9e12d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ── New permission definitions ──────────────────────────────────────────────

NEW_PERMISOS = [
    ("liquidaciones:ver", "liquidaciones", "ver",
     "Ver liquidaciones y KPIs"),
    ("liquidaciones:cerrar", "liquidaciones", "cerrar",
     "Cerrar liquidaciones (Abierta → Cerrada)"),
    ("liquidaciones:exportar", "liquidaciones", "exportar",
     "Exportar liquidaciones a CSV"),
    ("liquidaciones:configurar-salarios", "liquidaciones", "configurar-salarios",
     "Configurar grilla salarial (base y plus)"),
    ("liquidaciones:gestionar-facturas", "liquidaciones", "gestionar-facturas",
     "Gestionar facturas de docentes facturantes"),
]

# ── RolPermiso assignments ─────────────────────────────────────────────────
# (role_name, permiso_codigo, alcance)

NEW_ROL_PERMISOS = [
    ("FINANZAS", "liquidaciones:ver", "global"),
    ("FINANZAS", "liquidaciones:cerrar", "global"),
    ("FINANZAS", "liquidaciones:exportar", "global"),
    ("FINANZAS", "liquidaciones:configurar-salarios", "global"),
    ("FINANZAS", "liquidaciones:gestionar-facturas", "global"),
    ("ADMIN", "liquidaciones:ver", "global"),
]


def upgrade() -> None:
    """Seed new liquidaciones permissions and role assignments."""

    import uuid
    from datetime import datetime, timezone

    conn = op.get_bind()

    # ── Look up existing role IDs ────────────────────────────────────────
    rol_rows = conn.execute(
        sa.text("SELECT nombre, id FROM rol WHERE deleted_at IS NULL"),
    ).fetchall()
    rol_ids = {row[0]: row[1] for row in rol_rows}

    # ── Insert new permissions (skip if already exist) ───────────────────
    permiso_ids = {}
    for codigo, modulo, accion, descripcion in NEW_PERMISOS:
        # Check if permission already exists
        existing = conn.execute(
            sa.text("SELECT id FROM permiso WHERE codigo = :codigo AND deleted_at IS NULL"),
            {"codigo": codigo},
        ).fetchone()

        if existing:
            permiso_ids[codigo] = existing[0]
            continue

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

    # ── Insert RolPermiso assignments (skip if already exist) ───────────
    now = datetime.now(timezone.utc)
    for role_name, permiso_codigo, alcance in NEW_ROL_PERMISOS:
        rol_id = rol_ids.get(role_name)
        if rol_id is None:
            continue

        permiso_id = permiso_ids.get(permiso_codigo)
        if permiso_id is None:
            continue

        # Check if assignment already exists
        existing = conn.execute(
            sa.text(
                "SELECT id FROM rol_permiso "
                "WHERE rol_id = :rol_id AND permiso_id = :permiso_id AND deleted_at IS NULL"
            ),
            {"rol_id": rol_id, "permiso_id": permiso_id},
        ).fetchone()

        if existing:
            continue

        rpid = uuid.uuid4()
        conn.execute(
            sa.text(
                """INSERT INTO rol_permiso (id, rol_id, permiso_id, alcance,
                                            created_at, updated_at)
                   VALUES (:id, :rol_id, :permiso_id, :alcance, :now, :now)"""
            ),
            {
                "id": rpid,
                "rol_id": rol_id,
                "permiso_id": permiso_id,
                "alcance": alcance,
                "now": now,
            },
        )


def downgrade() -> None:
    """Remove seeded permissions and their RolPermiso entries."""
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

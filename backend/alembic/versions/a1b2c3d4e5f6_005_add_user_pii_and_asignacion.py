"""005_add_user_pii_and_asignacion

Adds PII columns to ``user`` table, creates ``estado_usuario`` ENUM,
and creates the ``asignacion`` table.

NOTE: Permissions ``usuarios:gestionar`` and ``equipos:asignar`` were
already seeded in migration 003 (C-04). Their RolPermiso assignments
(``usuarios:gestionar`` → ADMIN, ``equipos:asignar`` → COORDINADOR/ADMIN)
are also already present from that migration. No additional seed data
is needed.

Revision ID: a1b2c3d4e5f6
Revises: f3454ff56540
Create Date: 2026-06-09 11:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f3454ff56540"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema — create ENUM, add PII columns, create asignacion table."""

    # ── Create ENUM type ────────────────────────────────────────────
    sa.Enum("ACTIVO", "INACTIVO", name="estado_usuario").create(op.get_bind())

    # ── Add PII columns to user table ───────────────────────────────
    op.add_column(
        "user",
        sa.Column("dni", sa.String(255), nullable=True,
                   comment="Encrypted DNI (Fernet AES-256)"),
    )
    op.add_column(
        "user",
        sa.Column("cuil", sa.String(255), nullable=True,
                   comment="Encrypted CUIL (Fernet AES-256)"),
    )
    op.add_column(
        "user",
        sa.Column("cbu", sa.String(255), nullable=True,
                   comment="Encrypted CBU (Fernet AES-256)"),
    )
    op.add_column(
        "user",
        sa.Column("alias_cbu", sa.String(255), nullable=True,
                   comment="Encrypted alias CBU (Fernet AES-256)"),
    )
    op.add_column(
        "user",
        sa.Column("banco", sa.String(100), nullable=True),
    )
    op.add_column(
        "user",
        sa.Column("regional", sa.String(100), nullable=True),
    )
    op.add_column(
        "user",
        sa.Column("legajo", sa.String(50), nullable=True),
    )
    op.add_column(
        "user",
        sa.Column("legajo_profesional", sa.String(50), nullable=True),
    )
    op.add_column(
        "user",
        sa.Column("facturador", sa.Boolean(),
                   nullable=False, server_default="false"),
    )
    op.add_column(
        "user",
        sa.Column(
            "estado",
            postgresql.ENUM("ACTIVO", "INACTIVO", name="estado_usuario",
                            create_type=False),
            nullable=False,
            server_default="ACTIVO",
        ),
    )

    # ── Create asignacion table ─────────────────────────────────────
    op.create_table(
        "asignacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("usuario_id", sa.UUID(), nullable=False),
        sa.Column("rol_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=True),
        sa.Column("carrera_id", sa.UUID(), nullable=True),
        sa.Column("cohorte_id", sa.UUID(), nullable=True),
        sa.Column("comisiones", sa.ARRAY(sa.Text()),
                  nullable=False, server_default="{}"),
        sa.Column("responsable_id", sa.UUID(), nullable=True),
        sa.Column("desde", sa.Date(), nullable=False),
        sa.Column("hasta", sa.Date(), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"],
                                name="fk_asignacion_tenant"),
        sa.ForeignKeyConstraint(["usuario_id"], ["user.id"],
                                name="fk_asignacion_usuario",
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["rol_id"], ["rol.id"],
                                name="fk_asignacion_rol",
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["materia_id"], ["materia.id"],
                                name="fk_asignacion_materia",
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["carrera_id"], ["carrera.id"],
                                name="fk_asignacion_carrera",
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["cohorte_id"], ["cohorte.id"],
                                name="fk_asignacion_cohorte",
                                ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["responsable_id"], ["user.id"],
                                name="fk_asignacion_responsable",
                                ondelete="RESTRICT"),
    )


def downgrade() -> None:
    """Downgrade schema — drop asignacion table, remove PII columns, drop ENUM."""
    op.drop_table("asignacion")

    op.drop_column("user", "estado")
    op.drop_column("user", "facturador")
    op.drop_column("user", "legajo_profesional")
    op.drop_column("user", "legajo")
    op.drop_column("user", "regional")
    op.drop_column("user", "banco")
    op.drop_column("user", "alias_cbu")
    op.drop_column("user", "cbu")
    op.drop_column("user", "cuil")
    op.drop_column("user", "dni")

    sa.Enum("ACTIVO", "INACTIVO", name="estado_usuario").drop(op.get_bind())

"""009_add_comunicacion_and_tenant_approval_flag

Creates the ``comunicacion`` table (tracked communication dispatch with
state machine) and adds ``requiere_aprobacion_masiva`` flag to ``tenant``.

Revision ID: f0a1b2c3d4e5
Revises: c7d9e0f1a2b3_008
Create Date: 2026-06-10 14:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f0a1b2c3d4e5"
down_revision: Union[str, Sequence[str], None] = "c7d9e0f1a2b3_008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create comunicacion table and add tenant flag."""

    # ── comunicacion table ─────────────────────────────────────────
    op.create_table(
        "comunicacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("enviado_por", sa.UUID(), nullable=False),
        sa.Column("lote_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=True),
        sa.Column("destinatario", sa.Text(), nullable=False),
        sa.Column("asunto", sa.String(500), nullable=False),
        sa.Column("cuerpo", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "Pendiente", "Enviando", "Enviado", "Error", "Cancelado",
                name="estado_comunicacion",
                create_constraint=True,
            ),
            nullable=False,
            server_default="Pendiente",
        ),
        sa.Column("error_msg", sa.Text(), nullable=True),
        sa.Column("enviado_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("aprobado_por", sa.UUID(), nullable=True),
        sa.Column("template_vars", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "deleted_at", sa.TIMESTAMP(timezone=True), nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_comunicacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["enviado_por"], ["user.id"],
            name="fk_comunicacion_enviado_por",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_comunicacion_materia_id",
        ),
        sa.ForeignKeyConstraint(
            ["aprobado_por"], ["user.id"],
            name="fk_comunicacion_aprobado_por",
        ),
    )

    op.create_index(
        "ix_comunicacion_lote_id", "comunicacion", ["lote_id"],
    )
    op.create_index(
        "ix_comunicacion_estado", "comunicacion", ["estado"],
    )
    op.create_index(
        "ix_comunicacion_tenant_estado",
        "comunicacion", ["tenant_id", "estado"],
    )

    # ── Add column to tenant ───────────────────────────────────────
    op.add_column(
        "tenant",
        sa.Column(
            "requiere_aprobacion_masiva", sa.Boolean(),
            nullable=False, server_default="false",
        ),
    )


def downgrade() -> None:
    """Remove comunicacion table, remove tenant flag, drop enum."""
    op.drop_column("tenant", "requiere_aprobacion_masiva")
    op.drop_table("comunicacion")
    sa.Enum(name="estado_comunicacion").drop(op.get_bind())

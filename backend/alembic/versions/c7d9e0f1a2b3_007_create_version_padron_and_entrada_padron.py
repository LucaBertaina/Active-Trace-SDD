"""007_create_version_padron_and_entrada_padron

Creates the ``version_padron`` table (versioned student roster snapshots)
and the ``entrada_padron`` table (individual student entries), both with
tenant isolation, soft-delete support, and appropriate indices.

Revision ID: c7d9e0f1a2b3
Revises: e7f8a9b0c1d2
Create Date: 2026-06-10 10:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c7d9e0f1a2b3"
down_revision: Union[str, Sequence[str], None] = "e7f8a9b0c1d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create version_padron and entrada_padron tables with indices."""

    # ── version_padron ──────────────────────────────────────────────
    op.create_table(
        "version_padron",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column(
            "activa", sa.Boolean(), nullable=False, server_default="false",
        ),
        sa.Column("cargado_por", sa.UUID(), nullable=False),
        sa.Column(
            "cargado_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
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
            name="fk_version_padron_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_version_padron_materia_id",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_version_padron_cohorte_id",
        ),
        sa.ForeignKeyConstraint(
            ["cargado_por"], ["user.id"],
            name="fk_version_padron_cargado_por",
        ),
        sa.UniqueConstraint(
            "tenant_id", "materia_id", "cohorte_id", "id",
            name="uq_version_padron_tenant_materia_cohorte_id",
        ),
    )

    op.create_index(
        "ix_version_padron_tenant_materia_cohorte",
        "version_padron",
        ["tenant_id", "materia_id", "cohorte_id"],
    )
    op.create_index(
        "ix_version_padron_tenant_activa",
        "version_padron",
        ["tenant_id", "activa"],
    )

    # ── entrada_padron ──────────────────────────────────────────────
    op.create_table(
        "entrada_padron",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("version_id", sa.UUID(), nullable=False),
        sa.Column("usuario_id", sa.UUID(), nullable=True),
        sa.Column("nombre", sa.String(150), nullable=False),
        sa.Column("apellidos", sa.String(150), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("email_hash", sa.String(64), nullable=False),
        sa.Column("comision", sa.String(50), nullable=True),
        sa.Column("regional", sa.String(100), nullable=True),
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
            name="fk_entrada_padron_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"], ["version_padron.id"],
            name="fk_entrada_padron_version_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["user.id"],
            name="fk_entrada_padron_usuario_id",
        ),
        sa.UniqueConstraint(
            "tenant_id", "version_id", "id",
            name="uq_entrada_padron_tenant_version_id",
        ),
    )

    op.create_index(
        "ix_entrada_padron_tenant_version",
        "entrada_padron",
        ["tenant_id", "version_id"],
    )
    op.create_index(
        "ix_entrada_padron_email_hash",
        "entrada_padron",
        ["email_hash"],
    )


def downgrade() -> None:
    """Drop entrada_padron and version_padron tables."""
    op.drop_table("entrada_padron")
    op.drop_table("version_padron")

"""c20_add_hilo_mensaje_and_mensaje

Creates the internal messaging system tables:
  - hilo_mensaje: conversation threads with participants as JSONB array
  - mensaje: individual messages within threads

Also adds a GIN index on hilo_mensaje.participantes for efficient
@> containment queries by participant UUID.

Revision ID: d9e0f1a2b3c4
Revises: d5e6f7a8b9c0
Create Date: 2026-06-15 19:45:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d9e0f1a2b3c4"
down_revision: Union[str, Sequence[str], None] = "d5e6f7a8b9c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema — create hilo_mensaje and mensaje tables."""

    # ── hilo_mensaje ──────────────────────────────────────────────────
    op.create_table(
        "hilo_mensaje",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("asunto", sa.String(length=200), nullable=False),
        sa.Column(
            "participantes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name="fk_hilo_mensaje_tenant"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_hilo_mensaje"),
    )

    # GIN index for efficient @> containment queries on participantes
    op.create_index(
        "ix_hilo_mensaje_participantes_gin",
        "hilo_mensaje",
        ["participantes"],
        postgresql_using="gin",
    )

    # ── mensaje ───────────────────────────────────────────────────────
    op.create_table(
        "mensaje",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("hilo_id", sa.UUID(), nullable=False),
        sa.Column("remitente_id", sa.UUID(), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("leido_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name="fk_mensaje_tenant"
        ),
        sa.ForeignKeyConstraint(
            ["hilo_id"],
            ["hilo_mensaje.id"],
            ondelete="RESTRICT",
            name="fk_mensaje_hilo",
        ),
        sa.ForeignKeyConstraint(
            ["remitente_id"],
            ["user.id"],
            ondelete="RESTRICT",
            name="fk_mensaje_remitente",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_mensaje"),
    )

    op.create_index(
        "ix_mensaje_hilo_id", "mensaje", ["hilo_id"],
    )


def downgrade() -> None:
    """Downgrade schema — drop mensaje and hilo_mensaje tables."""
    op.drop_table("mensaje")
    op.drop_table("hilo_mensaje")

"""c18_liquidaciones_honorarios

Creates 4 new tables for the liquidaciones/honorarios module:
  - salario_base: base salary per role with temporal validity
  - salario_plus: additional salary per grupo+rol with temporal validity
  - liquidacion: monthly payroll settlement per docente
  - factura: invoice records for facturante docentes

Also adds ``grupo_plus`` column (String 50, nullable) to ``materia``
for mapping materias to plus salary groups.

Revision ID: 33b54e9e12d6
Revises: b0c1d2e3f4a5
Create Date: 2026-06-15 19:13:45.147669

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "33b54e9e12d6"
down_revision: Union[str, Sequence[str], None] = "b0c1d2e3f4a5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema — create liquidacion tables + add grupo_plus to materia."""

    # ── Create enum types first (needed by table columns) ────────────
    op.execute("CREATE TYPE estado_liquidacion AS ENUM ('Abierta', 'Cerrada')")
    op.execute("CREATE TYPE estado_factura AS ENUM ('Pendiente', 'Abonada')")

    # ── salario_base ────────────────────────────────────────────────
    op.create_table(
        "salario_base",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("rol", sa.String(length=50), nullable=False),
        sa.Column("monto", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("desde", sa.Date(), nullable=False),
        sa.Column("hasta", sa.Date(), nullable=True),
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
            ["tenant_id"], ["tenant.id"], name="fk_salario_base_tenant"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_salario_base"),
    )

    # ── salario_plus ────────────────────────────────────────────────
    op.create_table(
        "salario_plus",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("grupo", sa.String(length=50), nullable=False),
        sa.Column("rol", sa.String(length=50), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("monto", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("desde", sa.Date(), nullable=False),
        sa.Column("hasta", sa.Date(), nullable=True),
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
            ["tenant_id"], ["tenant.id"], name="fk_salario_plus_tenant"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_salario_plus"),
    )

    # ── factura ─────────────────────────────────────────────────────
    op.create_table(
        "factura",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("usuario_id", sa.UUID(), nullable=False),
        sa.Column("periodo", sa.String(length=7), nullable=False),
        sa.Column("detalle", sa.Text(), nullable=False),
        sa.Column("referencia_archivo", sa.String(length=255), nullable=True),
        sa.Column("tamano_kb", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column(
            "estado",
            postgresql.ENUM(
                "Pendiente",
                "Abonada",
                name="estado_factura",
                create_type=False,
            ),
            nullable=False,
            server_default=sa.text("'Pendiente'::estado_factura"),
        ),
        sa.Column(
            "cargada_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("abonada_at", sa.TIMESTAMP(timezone=True), nullable=True),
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
            ["tenant_id"], ["tenant.id"], name="fk_factura_tenant"
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["user.id"],
            ondelete="RESTRICT",
            name="fk_factura_usuario",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_factura"),
    )

    # ── liquidacion ─────────────────────────────────────────────────
    op.create_table(
        "liquidacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column("periodo", sa.String(length=7), nullable=False),
        sa.Column("usuario_id", sa.UUID(), nullable=False),
        sa.Column("rol", sa.String(length=50), nullable=False),
        sa.Column("comisiones", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("monto_base", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("monto_plus", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("es_nexo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "excluido_por_factura",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "estado",
            postgresql.ENUM(
                "Abierta",
                "Cerrada",
                name="estado_liquidacion",
                create_type=False,
            ),
            nullable=False,
            server_default=sa.text("'Abierta'::estado_liquidacion"),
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
            ["cohorte_id"],
            ["cohorte.id"],
            ondelete="RESTRICT",
            name="fk_liquidacion_cohorte",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name="fk_liquidacion_tenant"
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["user.id"],
            ondelete="RESTRICT",
            name="fk_liquidacion_usuario",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_liquidacion"),
    )

    # ── materia: add grupo_plus ─────────────────────────────────────
    op.add_column(
        "materia",
        sa.Column("grupo_plus", sa.String(length=50), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema — drop all liquidacion tables and grupo_plus column."""

    # ── materia: remove grupo_plus ──────────────────────────────────
    op.drop_column("materia", "grupo_plus")

    # ── Drop tables (must happen before dropping types) ─────────────
    op.drop_table("liquidacion")
    op.drop_table("factura")
    op.drop_table("salario_plus")
    op.drop_table("salario_base")

    # ── Drop enum types ─────────────────────────────────────────────
    op.execute("DROP TYPE IF EXISTS estado_liquidacion")
    op.execute("DROP TYPE IF EXISTS estado_factura")

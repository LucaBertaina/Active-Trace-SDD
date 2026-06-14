"""011_add_evaluaciones_coloquios

Creates the ``evaluacion``, ``turno_evaluacion``, ``reserva_evaluacion``,
``resultado_evaluacion``, ``fecha_academica`` and ``padron_coloquio`` tables
for the Evaluaciones y Coloquios module (Épica 7 + F5.4, C-14).

This migration also creates the new enum types ``tipo_evaluacion`` and
``estado_reserva``.

Revision ID: 8724d736fd08
Revises: d4ba9d6601e5
Create Date: 2026-06-11 13:00:00.000000
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "8724d736fd08"
down_revision: Union[str, Sequence[str], None] = "d4ba9d6601e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create evaluacion, turno_evaluacion, reserva_evaluacion,
    resultado_evaluacion, fecha_academica and padron_coloquio tables."""

    # ── Enum types (DO block = safe IF NOT EXISTS) ───────────────────
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'tipo_evaluacion') THEN
                CREATE TYPE tipo_evaluacion AS ENUM ('Parcial', 'TP', 'Coloquio', 'Recuperatorio');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'estado_reserva') THEN
                CREATE TYPE estado_reserva AS ENUM ('Activa', 'Cancelada');
            END IF;
        END$$;
    """)

    # ── evaluacion table ────────────────────────────────────────────
    op.create_table(
        "evaluacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column(
            "tipo",
            postgresql.ENUM(
                "Parcial", "TP", "Coloquio", "Recuperatorio",
                name="tipo_evaluacion",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("instancia", sa.String(200), nullable=False),
        sa.Column("dias_disponibles", sa.Integer(), nullable=False, server_default="0"),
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
            name="fk_evaluacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_evaluacion_materia",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_evaluacion_cohorte",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_evaluacion_materia_id", "evaluacion", ["materia_id"],
    )
    op.create_index(
        "ix_evaluacion_cohorte_id", "evaluacion", ["cohorte_id"],
    )
    op.create_index(
        "ix_evaluacion_tenant_tipo",
        "evaluacion", ["tenant_id", "tipo"],
    )

    # ── turno_evaluacion table ──────────────────────────────────────
    op.create_table(
        "turno_evaluacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("evaluacion_id", sa.UUID(), nullable=False),
        sa.Column("fecha_hora", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("cupo_maximo", sa.Integer(), nullable=False, server_default="1"),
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
            name="fk_turno_evaluacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["evaluacion_id"], ["evaluacion.id"],
            name="fk_turno_evaluacion",
            ondelete="CASCADE",
        ),
    )

    op.create_index(
        "ix_turno_evaluacion_evaluacion_id",
        "turno_evaluacion", ["evaluacion_id"],
    )
    op.create_index(
        "ix_turno_evaluacion_fecha_hora",
        "turno_evaluacion", ["fecha_hora"],
    )

    # ── reserva_evaluacion table ─────────────────────────────────────
    op.create_table(
        "reserva_evaluacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("turno_id", sa.UUID(), nullable=False),
        sa.Column("alumno_id", sa.UUID(), nullable=False),
        sa.Column(
            "estado",
            postgresql.ENUM(
                "Activa", "Cancelada",
                name="estado_reserva",
                create_type=False,
            ),
            nullable=False,
            server_default="Activa",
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
        sa.UniqueConstraint(
            "turno_id", "alumno_id",
            name="uq_reserva_evaluacion_turno_alumno",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_reserva_evaluacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["turno_id"], ["turno_evaluacion.id"],
            name="fk_reserva_turno",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["alumno_id"], ["user.id"],
            name="fk_reserva_alumno",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_reserva_evaluacion_turno_id",
        "reserva_evaluacion", ["turno_id"],
    )
    op.create_index(
        "ix_reserva_evaluacion_alumno_id",
        "reserva_evaluacion", ["alumno_id"],
    )
    op.create_index(
        "ix_reserva_evaluacion_estado",
        "reserva_evaluacion", ["estado"],
    )

    # ── resultado_evaluacion table ───────────────────────────────────
    op.create_table(
        "resultado_evaluacion",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("evaluacion_id", sa.UUID(), nullable=False),
        sa.Column("alumno_id", sa.UUID(), nullable=False),
        sa.Column("nota_final", sa.String(50), nullable=False),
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
            name="fk_resultado_evaluacion_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["evaluacion_id"], ["evaluacion.id"],
            name="fk_resultado_evaluacion",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["alumno_id"], ["user.id"],
            name="fk_resultado_alumno",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_resultado_evaluacion_evaluacion_id",
        "resultado_evaluacion", ["evaluacion_id"],
    )
    op.create_index(
        "ix_resultado_evaluacion_alumno_id",
        "resultado_evaluacion", ["alumno_id"],
    )

    # ── fecha_academica table ────────────────────────────────────────
    op.create_table(
        "fecha_academica",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("materia_id", sa.UUID(), nullable=False),
        sa.Column("cohorte_id", sa.UUID(), nullable=False),
        sa.Column(
            "tipo",
            postgresql.ENUM(
                "Parcial", "TP", "Coloquio", "Recuperatorio",
                name="tipo_evaluacion",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("periodo", sa.String(20), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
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
            name="fk_fecha_academica_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["materia_id"], ["materia.id"],
            name="fk_fecha_academica_materia",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["cohorte_id"], ["cohorte.id"],
            name="fk_fecha_academica_cohorte",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_fecha_academica_materia_id",
        "fecha_academica", ["materia_id"],
    )
    op.create_index(
        "ix_fecha_academica_cohorte_id",
        "fecha_academica", ["cohorte_id"],
    )
    op.create_index(
        "ix_fecha_academica_periodo",
        "fecha_academica", ["periodo"],
    )
    op.create_index(
        "ix_fecha_academica_tenant_materia_periodo",
        "fecha_academica", ["tenant_id", "materia_id", "periodo"],
    )

    # ── padron_coloquio table ────────────────────────────────────────
    op.create_table(
        "padron_coloquio",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("tenant_id", sa.UUID(), nullable=False),
        sa.Column("evaluacion_id", sa.UUID(), nullable=False),
        sa.Column("alumno_id", sa.UUID(), nullable=False),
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
        sa.UniqueConstraint(
            "evaluacion_id", "alumno_id",
            name="uq_padron_coloquio_evaluacion_alumno",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"],
            name="fk_padron_coloquio_tenant_id",
        ),
        sa.ForeignKeyConstraint(
            ["evaluacion_id"], ["evaluacion.id"],
            name="fk_padron_coloquio_evaluacion",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["alumno_id"], ["user.id"],
            name="fk_padron_coloquio_alumno",
            ondelete="RESTRICT",
        ),
    )

    op.create_index(
        "ix_padron_coloquio_evaluacion_id",
        "padron_coloquio", ["evaluacion_id"],
    )
    op.create_index(
        "ix_padron_coloquio_alumno_id",
        "padron_coloquio", ["alumno_id"],
    )


def downgrade() -> None:
    """Drop all evaluacion-related tables and enum types."""
    op.drop_table("padron_coloquio")
    op.drop_table("fecha_academica")
    op.drop_table("resultado_evaluacion")
    op.drop_table("reserva_evaluacion")
    op.drop_table("turno_evaluacion")
    op.drop_table("evaluacion")

    op.execute("DROP TYPE IF EXISTS estado_reserva")
    op.execute("DROP TYPE IF EXISTS tipo_evaluacion")

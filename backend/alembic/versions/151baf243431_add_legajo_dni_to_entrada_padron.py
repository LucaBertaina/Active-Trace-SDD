"""add_legajo_dni_to_entrada_padron

Adds ``legajo`` and ``dni`` columns to ``entrada_padron`` that were added
to the model after the original migration (007) was created.

Revision ID: 151baf243431
Revises: d9e0f1a2b3c4
Create Date: 2026-06-18 11:22:24.762131

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '151baf243431'
down_revision: Union[str, Sequence[str], None] = 'd9e0f1a2b3c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add legajo and dni columns to entrada_padron."""
    op.add_column(
        'entrada_padron',
        sa.Column(
            'legajo', sa.String(length=50), nullable=True,
            comment='Student enrollment / file number (matrícula)',
        ),
    )
    op.add_column(
        'entrada_padron',
        sa.Column(
            'dni', sa.String(length=20), nullable=True,
            comment='National ID document number',
        ),
    )


def downgrade() -> None:
    """Remove legajo and dni columns from entrada_padron."""
    op.drop_column('entrada_padron', 'dni')
    op.drop_column('entrada_padron', 'legajo')

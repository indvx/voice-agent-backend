"""rename_exotel_call_sid_to_call_sid

Revision ID: 6021df83afb4
Revises: 83e4899e05bd
Create Date: 2026-11-21 17:45:21.072428

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6021df83afb4'
down_revision: Union[str, Sequence[str], None] = '83e4899e05bd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('calls', 'exotel_call_sid', new_column_name='call_sid')
    op.execute('ALTER INDEX ix_calls_exotel_call_sid RENAME TO ix_calls_call_sid;')


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('calls', 'call_sid', new_column_name='exotel_call_sid')
    op.execute('ALTER INDEX ix_calls_call_sid RENAME TO ix_calls_exotel_call_sid;')

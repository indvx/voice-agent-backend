"""add_telephony_to_calls_table

Revision ID: 5a8c9fd2800a
Revises: 6021df83afb4
Create Date: 2026-11-21 17:55:01.047688

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5a8c9fd2800a'
down_revision: Union[str, Sequence[str], None] = '6021df83afb4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    telephony_enum = sa.Enum('exotel', 'twilio', 'plivo', 'telnyx', name='telephony')
    telephony_enum.create(op.get_bind(), checkfirst=True)
    op.add_column('calls', sa.Column('telephony', telephony_enum, server_default='exotel', nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('calls', 'telephony')
    sa.Enum(name='telephony').drop(op.get_bind(), checkfirst=True)

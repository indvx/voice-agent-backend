"""add_local_to_telephony_enum

Revision ID: 5ff623ec69b7
Revises: 91d9daadda2d
Create Date: 2026-12-02 17:42:03.855217

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5ff623ec69b7'
down_revision: Union[str, Sequence[str], None] = '91d9daadda2d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE telephony ADD VALUE IF NOT EXISTS 'local'")


def downgrade() -> None:
    """Downgrade schema."""
    pass

"""merge

Revision ID: 0718c2cb4c3c
Revises: 0b1113d275fa, 60c7d2a9f44f
Create Date: 2024-11-07 11:42:13.116128

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0718c2cb4c3c'
down_revision: Union[str, None] = ('0b1113d275fa', '60c7d2a9f44f')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

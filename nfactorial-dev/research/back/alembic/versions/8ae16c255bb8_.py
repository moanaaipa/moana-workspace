"""empty message

Revision ID: 8ae16c255bb8
Revises: 1df6ad91cc32, bfdf171addd0
Create Date: 2024-12-26 10:36:04.983165

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ae16c255bb8'
down_revision: Union[str, None] = ('1df6ad91cc32', 'bfdf171addd0')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

"""Add Ossein calls

Revision ID: 9f012370d387
Revises: c4a1a61cd13b
Create Date: 2025-02-10 11:09:33.629204

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f012370d387'
down_revision: Union[str, None] = 'c4a1a61cd13b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Define the enum type
scoreenum = sa.Enum('MISSED', 'BAD', 'NOT_BAD', 'GOOD', 'EXCELLENT', name='scoreenum')

def upgrade() -> None:
    # Ensure the ENUM type exists before using it
    op.execute("CREATE TYPE scoreenum AS ENUM ('MISSED', 'BAD', 'NOT_BAD', 'GOOD', 'EXCELLENT');")

    # Add columns after creating ENUM type
    op.add_column('calls', sa.Column('greeting_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('needs_analysis_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('solution_presentation_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('objection_handling_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('closing_attempt_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('communication_skills_score', scoreenum, nullable=True))
    op.add_column('calls', sa.Column('overall_structure_score', scoreenum, nullable=True))

def downgrade() -> None:
    # Drop the columns first
    op.drop_column('calls', 'overall_structure_score')
    op.drop_column('calls', 'communication_skills_score')
    op.drop_column('calls', 'closing_attempt_score')
    op.drop_column('calls', 'objection_handling_score')
    op.drop_column('calls', 'solution_presentation_score')
    op.drop_column('calls', 'needs_analysis_score')
    op.drop_column('calls', 'greeting_score')

    # Drop the ENUM type after dropping all columns that use it
    op.execute("DROP TYPE scoreenum;")
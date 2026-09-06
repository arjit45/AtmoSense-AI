"""add raw_observation immutability triggers

Revision ID: a8f91b2c3d4e
Revises: 740e580fe25c
Create Date: 2026-09-06 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = 'a8f91b2c3d4e'
down_revision: Union[str, None] = '740e580fe25c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TRIGGER IF NOT EXISTS raw_observation_no_update
        BEFORE UPDATE ON raw_observation
        BEGIN
            SELECT RAISE(ABORT, 'raw_observation is immutable: UPDATE not permitted');
        END;
    """)
    op.execute("""
        CREATE TRIGGER IF NOT EXISTS raw_observation_no_delete
        BEFORE DELETE ON raw_observation
        BEGIN
            SELECT RAISE(ABORT, 'raw_observation is immutable: DELETE not permitted');
        END;
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS raw_observation_no_update;")
    op.execute("DROP TRIGGER IF EXISTS raw_observation_no_delete;")

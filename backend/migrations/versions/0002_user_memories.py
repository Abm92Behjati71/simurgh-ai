"""Add user-controlled memories.

Revision ID: 0002_user_memories
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

from app.database import Base
from app import models  # noqa: F401 - register model metadata

revision = "0002_user_memories"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "user_memories" not in sa.inspect(bind).get_table_names():
        Base.metadata.tables["user_memories"].create(bind=bind)


def downgrade():
    bind = op.get_bind()
    if "user_memories" in sa.inspect(bind).get_table_names():
        Base.metadata.tables["user_memories"].drop(bind=bind)

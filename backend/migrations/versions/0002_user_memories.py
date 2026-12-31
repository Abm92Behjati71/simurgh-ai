"""Add user-controlled memories.

Revision ID: 0002_user_memories
Revises: 0001_initial
"""
from alembic import op

from app.database import Base
from app import models  # noqa: F401 - register model metadata

revision = "0002_user_memories"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    Base.metadata.tables["user_memories"].create(bind=op.get_bind(), checkfirst=True)


def downgrade():
    Base.metadata.tables["user_memories"].drop(bind=op.get_bind(), checkfirst=True)

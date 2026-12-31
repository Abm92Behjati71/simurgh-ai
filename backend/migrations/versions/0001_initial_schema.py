"""Create initial SIMURGH schema.

Revision ID: 0001_initial
Revises:
"""
from alembic import op

from app.database import Base
from app import models  # noqa: F401 - register model metadata

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

INITIAL_TABLES = ("users", "user_sessions", "conversations", "messages", "documents")


def upgrade():
    bind = op.get_bind()
    for name in INITIAL_TABLES:
        Base.metadata.tables[name].create(bind=bind, checkfirst=True)


def downgrade():
    bind = op.get_bind()
    for name in reversed(INITIAL_TABLES):
        Base.metadata.tables[name].drop(bind=bind, checkfirst=True)

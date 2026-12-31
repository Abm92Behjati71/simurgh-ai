"""Add user-controlled memories.

Revision ID: 0002_user_memories
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_user_memories"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "user_memories" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "user_memories",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("content", sa.String(length=1000), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_user_memories_user_id", "user_memories", ["user_id"])


def downgrade():
    bind = op.get_bind()
    if "user_memories" in sa.inspect(bind).get_table_names():
        op.drop_index("ix_user_memories_user_id", table_name="user_memories")
        op.drop_table("user_memories")

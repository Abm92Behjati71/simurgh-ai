"""Add explicit memory opt-in setting.

Revision ID: 0003_memory_opt_in
Revises: 0002_user_memories
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_memory_opt_in"
down_revision = "0002_user_memories"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "memory_enabled" not in columns:
        op.add_column(
            "users",
            sa.Column("memory_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        )


def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "memory_enabled" in columns:
        op.drop_column("users", "memory_enabled")

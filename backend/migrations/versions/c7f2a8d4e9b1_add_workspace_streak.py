"""add streak tracking fields to user_workspaces

Revision ID: c7f2a8d4e9b1
Revises: a1c4e7f9b2d8
"""

import sqlalchemy as sa
from alembic import op


revision = "c7f2a8d4e9b1"
down_revision = "a1c4e7f9b2d8"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("user_workspaces")}
    with op.batch_alter_table("user_workspaces") as batch_op:
        if "streak_count" not in columns:
            batch_op.add_column(sa.Column("streak_count", sa.Integer(), nullable=False, server_default="0"))
        if "best_streak" not in columns:
            batch_op.add_column(sa.Column("best_streak", sa.Integer(), nullable=False, server_default="0"))
        if "last_active_date" not in columns:
            batch_op.add_column(sa.Column("last_active_date", sa.String(), nullable=True))
        if "streak_history" not in columns:
            batch_op.add_column(sa.Column("streak_history", sa.JSON(), nullable=False, server_default="[]"))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("user_workspaces")}
    with op.batch_alter_table("user_workspaces") as batch_op:
        for name in ("streak_history", "last_active_date", "best_streak", "streak_count"):
            if name in columns:
                batch_op.drop_column(name)

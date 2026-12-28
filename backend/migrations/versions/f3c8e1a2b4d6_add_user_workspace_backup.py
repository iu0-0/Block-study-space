"""add user workspace backup table

Revision ID: f3c8e1a2b4d6
Revises: e7b4a2c9d1f3
"""

import sqlalchemy as sa
from alembic import op


revision = "f3c8e1a2b4d6"
down_revision = "e7b4a2c9d1f3"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "user_workspaces" in inspector.get_table_names():
        return
    op.create_table(
        "user_workspaces",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("todo_lists", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("active_todo_id", sa.String(), nullable=False, server_default="default"),
        sa.Column("theme", sa.String(), nullable=False, server_default="light"),
        sa.Column("language", sa.String(), nullable=False, server_default="en-IN"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_user_workspaces_user_id", "user_workspaces", ["user_id"], unique=True)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "user_workspaces" in inspector.get_table_names():
        op.drop_index("ix_user_workspaces_user_id", table_name="user_workspaces")
        op.drop_table("user_workspaces")

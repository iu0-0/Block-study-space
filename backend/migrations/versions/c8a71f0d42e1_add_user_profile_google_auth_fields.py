"""add user profile and Google auth fields

Revision ID: c8a71f0d42e1
Revises: 2183db4df0b9
"""

import sqlalchemy as sa
from alembic import op

revision = "c8a71f0d42e1"
down_revision = "2183db4df0b9"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("profile_picture", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("auth_provider", sa.String(), nullable=False, server_default="password"))
        batch_op.add_column(sa.Column("provider_subject", sa.String(), nullable=True))
        batch_op.alter_column("password_hash", existing_type=sa.String(), nullable=True)
        batch_op.create_index("ix_users_provider_subject", ["provider_subject"], unique=True)

    op.execute("UPDATE users SET name = substr(email, 1, instr(email, '@') - 1) WHERE name IS NULL")
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("auth_provider", existing_type=sa.String(), server_default=None)


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_provider_subject")
        batch_op.alter_column("password_hash", existing_type=sa.String(), nullable=False)
        batch_op.drop_column("provider_subject")
        batch_op.drop_column("auth_provider")
        batch_op.drop_column("profile_picture")
        batch_op.drop_column("name")

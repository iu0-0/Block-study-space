"""remove Google auth fields

Revision ID: d4e8a2c1f6b0
Revises: c8a71f0d42e1
"""

import sqlalchemy as sa
from alembic import op


revision = "d4e8a2c1f6b0"
down_revision = "c8a71f0d42e1"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("users")}

    if "provider_subject" in columns:
        with op.batch_alter_table("users") as batch_op:
            batch_op.drop_index("ix_users_provider_subject")
            batch_op.drop_column("provider_subject")

    if "auth_provider" in columns:
        with op.batch_alter_table("users") as batch_op:
            batch_op.drop_column("auth_provider")

    if "password_hash" in columns:
        op.execute("UPDATE users SET password_hash = '' WHERE password_hash IS NULL")
        with op.batch_alter_table("users") as batch_op:
            batch_op.alter_column("password_hash", existing_type=sa.String(), nullable=False)


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("auth_provider", sa.String(), nullable=False, server_default="password")
        )
        batch_op.add_column(sa.Column("provider_subject", sa.String(), nullable=True))
        batch_op.create_index("ix_users_provider_subject", ["provider_subject"], unique=True)
        batch_op.alter_column("password_hash", existing_type=sa.String(), nullable=True)

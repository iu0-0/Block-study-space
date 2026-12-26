"""add user profile fields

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

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("UPDATE users SET name = split_part(email, '@', 1) WHERE name IS NULL")
    else:
        op.execute("UPDATE users SET name = substr(email, 1, instr(email, '@') - 1) WHERE name IS NULL")


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("profile_picture")
        batch_op.drop_column("name")

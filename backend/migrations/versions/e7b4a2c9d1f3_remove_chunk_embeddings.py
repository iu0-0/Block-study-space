"""remove chunk embedding vectors

Revision ID: e7b4a2c9d1f3
Revises: d4e8a2c1f6b0
"""

import sqlalchemy as sa
from alembic import op


revision = "e7b4a2c9d1f3"
down_revision = "d4e8a2c1f6b0"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("chunks")}
    if "embedding" in columns:
        with op.batch_alter_table("chunks") as batch_op:
            batch_op.drop_column("embedding")


def downgrade():
    with op.batch_alter_table("chunks") as batch_op:
        batch_op.add_column(sa.Column("embedding", sa.JSON(), nullable=False, server_default="[]"))

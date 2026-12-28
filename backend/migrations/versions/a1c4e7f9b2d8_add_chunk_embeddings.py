"""add nullable chunk embeddings column for Token Factory semantic search

Revision ID: a1c4e7f9b2d8
Revises: f3c8e1a2b4d6
"""

import sqlalchemy as sa
from alembic import op


revision = "a1c4e7f9b2d8"
down_revision = "f3c8e1a2b4d6"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("chunks")}
    if "embedding" not in columns:
        with op.batch_alter_table("chunks") as batch_op:
            batch_op.add_column(sa.Column("embedding", sa.JSON(), nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("chunks")}
    if "embedding" in columns:
        with op.batch_alter_table("chunks") as batch_op:
            batch_op.drop_column("embedding")

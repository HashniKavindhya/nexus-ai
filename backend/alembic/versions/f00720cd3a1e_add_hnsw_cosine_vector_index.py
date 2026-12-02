"""add hnsw cosine vector index

Revision ID: f00720cd3a1e
Revises: 37c918defcd7
Create Date: 2026-12-02 10:58:18.617157

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f00720cd3a1e'
down_revision: Union[str, Sequence[str], None] = '37c918defcd7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():

    op.execute("""
        CREATE INDEX ix_chunks_embedding_hnsw
        ON document_chunks
        USING hnsw (
            embedding vector_cosine_ops
        )
    """)


def downgrade():

    op.execute("""
        DROP INDEX ix_chunks_embedding_hnsw
    """)

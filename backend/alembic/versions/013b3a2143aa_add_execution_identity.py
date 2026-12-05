"""Add idempotent research exchanges and owner corpus revisions."""

from alembic import op
import sqlalchemy as sa

revision = "013b3a2143aa"
down_revision = "9bbc35cf2151"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("corpus_revision", sa.BigInteger(), nullable=False, server_default="0"))
    op.add_column("messages", sa.Column("request_id", sa.Uuid(), nullable=True))
    op.create_unique_constraint("uq_messages_conversation_request", "messages", ["conversation_id", "request_id"])


def downgrade():
    op.drop_constraint("uq_messages_conversation_request", "messages", type_="unique")
    op.drop_column("messages", "request_id")
    op.drop_column("users", "corpus_revision")

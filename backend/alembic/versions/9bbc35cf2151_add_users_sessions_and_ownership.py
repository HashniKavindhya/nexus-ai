"""Add users, server-side sessions and data ownership."""

from alembic import op
import sqlalchemy as sa

revision = "9bbc35cf2151"
down_revision = "4bd50b157500"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
    )
    op.create_table(
        "user_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])
    for table in ("documents", "conversations"):
        op.add_column(table, sa.Column("owner_id", sa.Integer(), nullable=True))
        op.create_foreign_key(f"fk_{table}_owner", table, "users", ["owner_id"], ["id"])
        op.create_index(f"ix_{table}_owner_id", table, ["owner_id"])
    op.drop_constraint("documents_file_hash_key", "documents", type_="unique")
    op.create_unique_constraint("uq_documents_owner_hash", "documents", ["owner_id", "file_hash"])


def downgrade():
    # PostgreSQL aborts the transaction if different owners uploaded the same PDF.
    op.create_unique_constraint("documents_file_hash_key", "documents", ["file_hash"])
    op.drop_constraint("uq_documents_owner_hash", "documents", type_="unique")
    for table in ("documents", "conversations"):
        op.drop_index(f"ix_{table}_owner_id", table_name=table)
        op.drop_constraint(f"fk_{table}_owner", table, type_="foreignkey")
        op.drop_column(table, "owner_id")
    op.drop_table("user_sessions")
    op.drop_table("users")

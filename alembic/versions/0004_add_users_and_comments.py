"""Add ticket owners and comments with authors."""
from alembic import op
import sqlalchemy as sa


revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("display_name", sa.String(100), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.add_column("tickets", sa.Column("owner_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_tickets_owner_id", "tickets", "users", ["owner_id"], ["id"], ondelete="SET NULL"
    )
    op.create_index("ix_tickets_owner_id", "tickets", ["owner_id"])
    op.create_table(
        "comments",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("ticket_id", sa.BigInteger(), nullable=False),
        sa.Column("author_id", sa.BigInteger(), nullable=False),
        sa.Column("text", sa.String(1000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.current_timestamp(), nullable=False),
        sa.ForeignKeyConstraint(
            ["ticket_id"], ["tickets.id"], name="fk_comments_ticket_id", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["author_id"], ["users.id"], name="fk_comments_author_id", ondelete="RESTRICT"
        ),
        sa.CheckConstraint("text ~ '[^[:space:]]'", name="ck_comments_text_not_blank"),
    )
    op.create_index("ix_comments_ticket_id", "comments", ["ticket_id"])
    op.create_index("ix_comments_author_id", "comments", ["author_id"])


def downgrade() -> None:
    op.drop_table("comments")
    op.drop_index("ix_tickets_owner_id", table_name="tickets")
    op.drop_constraint("fk_tickets_owner_id", "tickets", type_="foreignkey")
    op.drop_column("tickets", "owner_id")
    op.drop_table("users")

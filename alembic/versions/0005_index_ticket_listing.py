"""Index tickets by status and descending creation order."""
from alembic import op
from sqlalchemy import text


revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_tickets_status_created_at_id", "tickets",
        ["status", text("created_at DESC"), text("id DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_status_created_at_id", table_name="tickets")

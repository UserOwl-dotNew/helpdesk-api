"""Create the tickets schema from lab 5."""
from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tickets",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'NEW'"), nullable=False),
        sa.Column("priority", sa.String(10), server_default=sa.text("'NORMAL'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.current_timestamp(), nullable=False),
        sa.CheckConstraint("char_length(title) >= 3"),
        sa.CheckConstraint("char_length(description) >= 10"),
        sa.CheckConstraint("status IN ('NEW', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')"),
        sa.CheckConstraint("priority IN ('LOW', 'NORMAL', 'HIGH')"),
    )


def downgrade() -> None:
    op.drop_table("tickets")

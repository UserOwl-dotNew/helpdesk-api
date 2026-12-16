"""Baseline: existing lab 5 schema, adopted without deleting rows."""
from alembic import op
import sqlalchemy as sa

revision = "0001_lab5"
down_revision = None
branch_labels = None
depends_on = None


def validate_existing(inspector):
    columns = {c["name"]: c for c in inspector.get_columns("tickets")}
    expected = {"id", "title", "description", "status", "priority", "created_at"}
    if set(columns) != expected:
        raise RuntimeError("Existing tickets columns do not match lab 5; inspect schema before migration.")
    checks = {c["name"] for c in inspector.get_check_constraints("tickets")}
    if not {"chk_ticket_title", "chk_ticket_description", "chk_ticket_status", "chk_ticket_priority"} <= checks:
        raise RuntimeError("Existing tickets constraints do not match lab 5.")
    if inspector.get_pk_constraint("tickets")["constrained_columns"] != ["id"]:
        raise RuntimeError("Expected primary key tickets.id.")
    if any(c["nullable"] for c in columns.values()):
        raise RuntimeError("Expected NOT NULL columns in tickets.")
    if not isinstance(columns["id"]["type"], sa.BigInteger) or not (columns["id"].get("identity") or {}).get("always"):
        raise RuntimeError("Expected BIGINT GENERATED ALWAYS AS IDENTITY for tickets.id.")
    for name, length in (("title", 120), ("status", 20), ("priority", 10)):
        t = columns[name]["type"]
        if not isinstance(t, sa.String) or t.length != length:
            raise RuntimeError(f"Unexpected type of tickets.{name}.")
    if not isinstance(columns["description"]["type"], sa.Text):
        raise RuntimeError("Expected TEXT for tickets.description.")
    t = columns["created_at"]["type"]
    if not isinstance(t, sa.DateTime) or not t.timezone:
        raise RuntimeError("Expected TIMESTAMPTZ for tickets.created_at.")
    if any(columns[name].get("default") is None for name in ("status", "priority", "created_at")):
        raise RuntimeError("Expected existing lab 5 defaults.")


def upgrade():
    # On a lab 5 database, verify its schema and record the baseline, without DDL on tickets.
    if not op.get_context().as_sql:
        inspector = sa.inspect(op.get_bind())
        if inspector.has_table("tickets"):
            validate_existing(inspector)
            return
    # On a fresh database, create the original table.
    op.create_table(
        "tickets",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'NEW'"), nullable=False),
        sa.Column("priority", sa.String(10), server_default=sa.text("'NORMAL'"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("char_length(title) >= 3", name="chk_ticket_title"),
        sa.CheckConstraint("char_length(description) >= 10", name="chk_ticket_description"),
        sa.CheckConstraint("status IN ('NEW', 'IN_PROGRESS', 'RESOLVED', 'CLOSED')", name="chk_ticket_status"),
        sa.CheckConstraint("priority IN ('LOW', 'NORMAL', 'HIGH')", name="chk_ticket_priority"),
    )


def downgrade():
    raise RuntimeError("Baseline downgrade disabled: tickets may contain existing lab 5 data.")

"""Create rooms, memberships, invitations, and room audit records.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-02 11:23:09.744009
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rooms",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("budget_min", sa.Numeric(), nullable=True),
        sa.Column("budget_max", sa.Numeric(), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("exchange_date", sa.Date(), nullable=True),
        sa.Column("exchange_type", sa.String(length=8), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "budget_max >= 0 AND budget_max < 'Infinity'::numeric", name="ck_rooms_budget_max"
        ),
        sa.CheckConstraint(
            "budget_min >= 0 AND budget_min < 'Infinity'::numeric", name="ck_rooms_budget_min"
        ),
        sa.CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_rooms_currency"),
        sa.CheckConstraint(
            "exchange_type IN ('together', 'secret')", name="ck_rooms_exchange_type"
        ),
        sa.CheckConstraint(
            "status IN ('registration', 'active', 'completed', 'cancelled')", name="ck_rooms_status"
        ),
        sa.CheckConstraint("budget_min <= budget_max", name="ck_rooms_budget_order"),
        sa.CheckConstraint("length(btrim(name)) BETWEEN 1 AND 30", name="ck_rooms_name"),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rooms_created_by", "rooms", ["created_by"], unique=False)
    op.create_table(
        "room_audit_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("safe_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_room_audit_log_room_id", "room_audit_log", ["room_id"], unique=False)
    op.create_table(
        "room_invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_room_invitations_code"),
    )
    op.create_index(
        "ix_room_invitations_active_room",
        "room_invitations",
        ["room_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )
    op.create_index("ix_room_invitations_room_id", "room_invitations", ["room_id"], unique=False)
    op.create_table(
        "room_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=6), nullable=False),
        sa.Column("participates", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=7), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status = 'active') = (left_at IS NULL)", name="ck_room_memberships_left_at"
        ),
        sa.CheckConstraint("role IN ('admin', 'member')", name="ck_room_memberships_role"),
        sa.CheckConstraint(
            "status IN ('active', 'left', 'removed')", name="ck_room_memberships_status"
        ),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "user_id", name="uq_room_memberships_room_user"),
    )
    op.create_index(
        "ix_room_memberships_room_status", "room_memberships", ["room_id", "status"], unique=False
    )
    op.create_index(
        "ix_room_memberships_user_status", "room_memberships", ["user_id", "status"], unique=False
    )


def downgrade() -> None:
    op.drop_table("room_memberships")
    op.drop_table("room_invitations")
    op.drop_table("room_audit_log")
    op.drop_table("rooms")

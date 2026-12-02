"""Persist draw results and the durable Telegram notification queue.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02 12:01:54.185532
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "telegram_dispatch",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("next_send_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_telegram_dispatch_singleton"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "telegram_channels",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("next_send_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reachable", sa.Boolean(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.bulk_insert(
        sa.table(
            "telegram_dispatch",
            sa.column("id", sa.Integer()),
            sa.column("next_send_at", sa.DateTime(timezone=True)),
        ),
        [{"id": 1, "next_send_at": datetime(1970, 1, 1, tzinfo=UTC)}],
    )
    op.create_table(
        "notification_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("event", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=8), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("deduplication_key", sa.String(length=160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lease_token", sa.Uuid(), nullable=True),
        sa.Column("last_error", sa.String(length=40), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status = 'sending') = (locked_until IS NOT NULL AND lease_token IS NOT NULL)",
            name="ck_notification_jobs_lease",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sending', 'sent', 'failed')", name="ck_notification_jobs_status"
        ),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("deduplication_key"),
    )
    op.create_index(
        "ix_notification_jobs_due", "notification_jobs", ["status", "next_attempt_at"], unique=False
    )
    op.create_index(
        "ix_notification_jobs_locked_until", "notification_jobs", ["locked_until"], unique=False
    )
    op.create_index(
        "ix_notification_jobs_room_event_created",
        "notification_jobs",
        ["room_id", "event", "created_at"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_room_memberships_room_id", "room_memberships", ["room_id", "id"]
    )
    op.create_table(
        "assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("giver_membership_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_membership_id", sa.Uuid(), nullable=False),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("gift_ready_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "giver_membership_id <> recipient_membership_id", name="ck_assignments_distinct"
        ),
        sa.ForeignKeyConstraint(
            ["room_id", "giver_membership_id"],
            ["room_memberships.room_id", "room_memberships.id"],
            name="fk_assignments_giver",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["room_id", "recipient_membership_id"],
            ["room_memberships.room_id", "room_memberships.id"],
            name="fk_assignments_recipient",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "giver_membership_id", name="uq_assignments_room_giver"),
        sa.UniqueConstraint(
            "room_id", "recipient_membership_id", name="uq_assignments_room_recipient"
        ),
    )
    op.create_index("ix_assignments_giver_membership", "assignments", ["giver_membership_id"])
    op.create_index(
        "ix_assignments_recipient_membership", "assignments", ["recipient_membership_id"]
    )


def downgrade() -> None:
    op.drop_table("assignments")
    op.drop_constraint("uq_room_memberships_room_id", "room_memberships", type_="unique")
    op.drop_table("notification_jobs")
    op.drop_table("telegram_channels")
    op.drop_table("telegram_dispatch")

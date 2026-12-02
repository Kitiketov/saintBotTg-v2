"""Use the existing notification queue for administrative publications."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.create_table(
        "telegram_publications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("content", JSONB(), nullable=False),
        sa.Column("room_id", sa.Uuid(), sa.ForeignKey("rooms.id", ondelete="SET NULL")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("remaining", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
    )
    op.alter_column("notification_jobs", "room_id", nullable=True)
    op.add_column(
        "notification_jobs",
        sa.Column("publication_id", sa.Uuid(), sa.ForeignKey("telegram_publications.id")),
    )
    op.create_index("ix_notification_jobs_publication", "notification_jobs", ["publication_id"])
    op.create_check_constraint(
        "ck_notification_jobs_target",
        "notification_jobs",
        "(room_id IS NULL) = (publication_id IS NOT NULL)",
    )
    op.create_check_constraint(
        "ck_notification_jobs_publication_event",
        "notification_jobs",
        "(event IN ('broadcast', 'broadcast_report')) = (publication_id IS NOT NULL)",
    )


def downgrade() -> None:
    # Older workers cannot interpret administrative jobs.
    jobs = sa.table("notification_jobs", sa.column("publication_id"))
    op.execute(jobs.delete().where(jobs.c.publication_id.is_not(None)))
    op.drop_constraint("ck_notification_jobs_publication_event", "notification_jobs", type_="check")
    op.drop_constraint("ck_notification_jobs_target", "notification_jobs", type_="check")
    op.drop_index("ix_notification_jobs_publication", table_name="notification_jobs")
    op.drop_column("notification_jobs", "publication_id")
    op.alter_column("notification_jobs", "room_id", nullable=False)
    op.drop_table("telegram_publications")

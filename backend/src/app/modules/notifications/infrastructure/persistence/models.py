from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class PublicationModel(Base):
    __tablename__ = "telegram_publications"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(10))
    revision: Mapped[int]
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    total: Mapped[int]
    remaining: Mapped[int]
    failed: Mapped[int]


class NotificationJobModel(Base):
    __tablename__ = "notification_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'sending', 'sent', 'failed')",
            name="ck_notification_jobs_status",
        ),
        CheckConstraint(
            "(status = 'sending') = (locked_until IS NOT NULL AND lease_token IS NOT NULL)",
            name="ck_notification_jobs_lease",
        ),
        Index("ix_notification_jobs_due", "status", "next_attempt_at"),
        Index("ix_notification_jobs_locked_until", "locked_until"),
        Index("ix_notification_jobs_room_event_created", "room_id", "event", "created_at"),
        Index("ix_notification_jobs_publication", "publication_id"),
        CheckConstraint(
            "(event IN ('broadcast', 'broadcast_report')) = (publication_id IS NOT NULL)",
            name="ck_notification_jobs_publication_event",
        ),
        CheckConstraint(
            "(room_id IS NULL) = (publication_id IS NOT NULL)",
            name="ck_notification_jobs_target",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    room_id: Mapped[UUID | None] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    publication_id: Mapped[UUID | None] = mapped_column(ForeignKey("telegram_publications.id"))
    event: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(8))
    attempts: Mapped[int]
    deduplication_key: Mapped[str] = mapped_column(String(160), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_token: Mapped[UUID | None]
    last_error: Mapped[str | None] = mapped_column(String(40))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TelegramDispatchModel(Base):
    __tablename__ = "telegram_dispatch"
    __table_args__ = (CheckConstraint("id = 1", name="ck_telegram_dispatch_singleton"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    next_send_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TelegramChannelModel(Base):
    __tablename__ = "telegram_channels"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    chat_id: Mapped[int] = mapped_column(BigInteger)
    next_send_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reachable: Mapped[bool | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

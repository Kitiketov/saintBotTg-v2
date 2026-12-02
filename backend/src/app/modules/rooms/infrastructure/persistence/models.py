from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class RoomModel(Base):
    __tablename__ = "rooms"
    __table_args__ = (
        CheckConstraint("length(btrim(name)) BETWEEN 1 AND 30", name="ck_rooms_name"),
        CheckConstraint(
            "status IN ('registration', 'active', 'completed', 'cancelled')",
            name="ck_rooms_status",
        ),
        CheckConstraint("exchange_type IN ('together', 'secret')", name="ck_rooms_exchange_type"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="ck_rooms_currency"),
        CheckConstraint(
            "budget_min >= 0 AND budget_min < 'Infinity'::numeric",
            name="ck_rooms_budget_min",
        ),
        CheckConstraint(
            "budget_max >= 0 AND budget_max < 'Infinity'::numeric",
            name="ck_rooms_budget_max",
        ),
        CheckConstraint("budget_min <= budget_max", name="ck_rooms_budget_order"),
        Index("ix_rooms_created_by", "created_by"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(12))
    budget_min: Mapped[Decimal | None] = mapped_column(Numeric)
    budget_max: Mapped[Decimal | None] = mapped_column(Numeric)
    currency: Mapped[str] = mapped_column(String(3))
    exchange_date: Mapped[date | None] = mapped_column(Date)
    exchange_type: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MembershipModel(Base):
    __tablename__ = "room_memberships"
    __table_args__ = (
        UniqueConstraint("room_id", "id", name="uq_room_memberships_room_id"),
        UniqueConstraint("room_id", "user_id", name="uq_room_memberships_room_user"),
        CheckConstraint("role IN ('admin', 'member')", name="ck_room_memberships_role"),
        CheckConstraint(
            "status IN ('active', 'left', 'removed')", name="ck_room_memberships_status"
        ),
        CheckConstraint(
            "(status = 'active') = (left_at IS NULL)", name="ck_room_memberships_left_at"
        ),
        Index("ix_room_memberships_user_status", "user_id", "status"),
        Index("ix_room_memberships_room_status", "room_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    role: Mapped[str] = mapped_column(String(6))
    participates: Mapped[bool]
    status: Mapped[str] = mapped_column(String(7))
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InvitationModel(Base):
    __tablename__ = "room_invitations"
    __table_args__ = (
        UniqueConstraint("code", name="uq_room_invitations_code"),
        Index(
            "ix_room_invitations_active_room",
            "room_id",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
        ),
        Index("ix_room_invitations_room_id", "room_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RoomAuditModel(Base):
    __tablename__ = "room_audit_log"
    __table_args__ = (Index("ix_room_audit_log_room_id", "room_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    room_id: Mapped[UUID] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    safe_metadata: Mapped[dict[str, str]] = mapped_column(JSONB)

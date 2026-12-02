from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class AssignmentModel(Base):
    __tablename__ = "assignments"
    __table_args__ = (
        Index("ix_assignments_giver_membership", "giver_membership_id"),
        Index("ix_assignments_recipient_membership", "recipient_membership_id"),
        UniqueConstraint("room_id", "giver_membership_id", name="uq_assignments_room_giver"),
        UniqueConstraint(
            "room_id", "recipient_membership_id", name="uq_assignments_room_recipient"
        ),
        CheckConstraint(
            "giver_membership_id <> recipient_membership_id", name="ck_assignments_distinct"
        ),
        ForeignKeyConstraint(
            ["room_id", "giver_membership_id"],
            ["room_memberships.room_id", "room_memberships.id"],
            name="fk_assignments_giver",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["room_id", "recipient_membership_id"],
            ["room_memberships.room_id", "room_memberships.id"],
            name="fk_assignments_recipient",
            ondelete="CASCADE",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    room_id: Mapped[UUID]
    giver_membership_id: Mapped[UUID]
    recipient_membership_id: Mapped[UUID]
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gift_ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

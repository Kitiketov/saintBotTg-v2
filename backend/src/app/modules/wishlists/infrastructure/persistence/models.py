from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class WishlistModel(Base):
    __tablename__ = "wishlists"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    membership_id: Mapped[UUID] = mapped_column(
        ForeignKey("room_memberships.id", ondelete="CASCADE"), unique=True
    )
    comment: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WishlistItemModel(Base):
    __tablename__ = "wishlist_items"
    __table_args__ = (
        CheckConstraint("length(btrim(title)) > 0", name="ck_wishlist_items_title"),
        CheckConstraint("position >= 0", name="ck_wishlist_items_position"),
        Index("ix_wishlist_items_wishlist_position", "wishlist_id", "position"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    wishlist_id: Mapped[UUID] = mapped_column(ForeignKey("wishlists.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(BigInteger)


class WishlistItemMediaModel(Base):
    __tablename__ = "wishlist_item_media"
    __table_args__ = (
        UniqueConstraint("item_id", "position", name="uq_wishlist_item_media_position"),
        CheckConstraint("position >= 0", name="ck_wishlist_item_media_position"),
        Index("ix_wishlist_item_media_media_id", "media_id"),
    )

    item_id: Mapped[UUID] = mapped_column(
        ForeignKey("wishlist_items.id", ondelete="CASCADE"), primary_key=True
    )
    media_id: Mapped[UUID] = mapped_column(ForeignKey("media_files.id"), primary_key=True)
    position: Mapped[int]

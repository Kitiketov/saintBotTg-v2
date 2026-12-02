from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class MediaFileModel(Base):
    __tablename__ = "media_files"
    __table_args__ = (
        CheckConstraint(
            "status IN ('uploading', 'ready', 'pending_delete')", name="ck_media_files_status"
        ),
        CheckConstraint("size_bytes > 0", name="ck_media_files_size"),
        Index("ix_media_files_cleanup_at", "cleanup_at"),
        Index("ix_media_files_owner_id", "owner_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    storage_key: Mapped[str] = mapped_column(String(80), unique=True)
    mime_type: Mapped[str] = mapped_column(String(32))
    size_bytes: Mapped[int]
    status: Mapped[str] = mapped_column(String(14))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cleanup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cleanup_attempts: Mapped[int]

"""Create membership wishlists and private media metadata.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02 11:44:27.919190
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "media_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("storage_key", sa.String(length=80), nullable=False),
        sa.Column("mime_type", sa.String(length=32), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=14), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cleanup_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cleanup_attempts", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "status IN ('uploading', 'ready', 'pending_delete')", name="ck_media_files_status"
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_media_files_size"),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index("ix_media_files_cleanup_at", "media_files", ["cleanup_at"], unique=False)
    op.create_index("ix_media_files_owner_id", "media_files", ["owner_id"], unique=False)
    op.create_table(
        "wishlists",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("membership_id", sa.Uuid(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["membership_id"], ["room_memberships.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("membership_id"),
    )
    op.create_table(
        "wishlist_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("wishlist_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("position", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("length(btrim(title)) > 0", name="ck_wishlist_items_title"),
        sa.CheckConstraint("position >= 0", name="ck_wishlist_items_position"),
        sa.ForeignKeyConstraint(["wishlist_id"], ["wishlists.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_wishlist_items_wishlist_position",
        "wishlist_items",
        ["wishlist_id", "position"],
        unique=False,
    )
    op.create_table(
        "wishlist_item_media",
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("media_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("position >= 0", name="ck_wishlist_item_media_position"),
        sa.ForeignKeyConstraint(["item_id"], ["wishlist_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["media_id"],
            ["media_files.id"],
        ),
        sa.PrimaryKeyConstraint("item_id", "media_id"),
        sa.UniqueConstraint("item_id", "position", name="uq_wishlist_item_media_position"),
    )
    op.create_index(
        "ix_wishlist_item_media_media_id", "wishlist_item_media", ["media_id"], unique=False
    )


def downgrade() -> None:
    op.drop_table("wishlist_item_media")
    op.drop_table("wishlist_items")
    op.drop_table("wishlists")
    op.drop_table("media_files")
